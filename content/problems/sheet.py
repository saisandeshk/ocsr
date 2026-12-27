#!/usr/bin/env python3
"""Goes through the problems of TrenTorch's DSA sheet and says what is wrong in them, with our files in place of theirs.

    python content/problems/sheet.py             # all 454, about a minute
    python content/problems/sheet.py NAME…       # these
    python content/problems/sheet.py --given     # writes given.json: which programs of a chapter's theory are the answer to a problem

For each: the starter takes the parameters that problem.json names, every example on the page is one of its cases and the solution
gives what stands there, solution and brute force agree on random small inputs, every case passes, and the slowest one takes less than
half of what is allowed. What we have added (afterwards.md) is looked at as well. TrenTorch is read from git, as in check.py.
"""

import ast
import concurrent.futures as cf
import contextlib
import copy
import functools
import importlib.util
import inspect
import io
import itertools
import json
import re
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from check import BASE, HERE, REF, REPO

SHEET = BASE + "14-dsa-sheet"
RUNTIME = "TrenTorch_Web/processes/curriculum-build/cases-runtime.py"
sys.set_int_max_str_digits(0)
sys.dont_write_bytecode = True  # our own files are imported from where they lie


def unpack(to: str) -> dict[str, Path]:
    """The sheet as it is in git: name → folder."""
    tar = subprocess.run(["git", "-C", str(REPO), "archive", REF, SHEET, RUNTIME], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(to, filter="data")
    out = {}
    for f in sorted(Path(to, SHEET).glob("*/*/*/problem.json")):
        m = re.search(r"^name: *['\"]?([\w.-]+)", (f.parent / "README.md").read_text(), re.M)
        out[m[1] if m else f.parent.name] = f.parent
    return out


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def said(problem: dict, page: str) -> list[tuple[str, str, str]]:
    """The examples of a page: (title, the call, what stands under Output)."""
    return [
        (m[1], m[2].strip(), m[3].rstrip("\n"))
        for m in re.finditer(r"\*\*(Example \d+)\*\*\s*Input:\s*```python\n(.*?)```\s*Output:\s*```text\n(.*?)```", page, re.S)
    ]


def look(name: str, folder: str, runtime: str) -> list[str]:
    at = lambda f: ours if (ours := HERE / name / f).is_file() else Path(folder, f)
    run = load(Path(runtime), "cases_runtime")
    problem, page = json.loads(at("problem.json").read_text()), at("README.md").read_text()
    fn, bad = problem["function"], []
    names = [p["name"] for p in fn["params"]]
    solution = getattr(load(at("solution.py"), "solution"), fn["name"])
    try:
        starter = getattr(load(at("starter.py"), "starter"), fn["name"])
        if (has := list(inspect.signature(starter).parameters)) != names:
            bad.append(f"the starter takes ({', '.join(has)}), problem.json says ({', '.join(names)})")
    except Exception as e:  # noqa: BLE001
        bad.append(f"the starter cannot be loaded: {e}")

    def answer(f, args):
        with contextlib.redirect_stdout(io.StringIO()):
            return run._canon(run.call_fn(problem, f, copy.deepcopy(args)))

    shown = [c for c in problem["cases"] if c.get("visible")]
    for (title, call, want), case in zip(said(problem, page), shown):
        got = answer(solution, {k: run._materialize(v) for k, v in case["input"].items()})
        try:
            told = run._canon(ast.literal_eval(want))
        except (ValueError, SyntaxError):
            told = want
        if told != got and f"{told}" != f"{got}":
            bad.append(f"{title} says {want!r}, the solution gives {got!r}")
        # The arguments, where they are written out: a tree or a list is only named there.
        try:
            tree = ast.parse(call.split("\n")[-1] if "=" not in call.split("#")[0].split("(")[0] else call)
            given = [ast.literal_eval(a) for a in tree.body[-1].value.args]
        except (ValueError, SyntaxError, AttributeError):
            continue
        if run._canon(given) != [case["input"][n] for n in names]:
            bad.append(f"{title} calls it with {call!r}, its case has {json.dumps(case['input'])[:200]}")
    if len(said(problem, page)) != len(shown):
        bad.append(f"the page has {len(said(problem, page))} examples, problem.json {len(shown)}")

    slow = {f.__name__: f for f in [getattr(load(at("brute.py"), "brute"), fn["name"])]} if at("brute.py").exists() else {}
    if slow and problem.get("stress"):
        brute, wrong = next(iter(slow.values())), 0
        for i in range(400):
            args = run.batch_args(problem, {"seed": 7}, i)
            a, b = answer(solution, args), answer(brute, args)
            if not run._same(a, b, problem.get("compare", "exact"), 1e-9) and not wrong:
                wrong = 1
                bad.append(f"solution {a!r} and brute force {b!r} differ on {json.dumps(args)[:300]}")
    limit, worst = problem.get("limits", {}).get("timeMs", 1000) * 0.45, (0.0, "")
    for case in problem["cases"]:
        spent = 0.0

        def timed(*a):
            nonlocal spent
            t = time.process_time()
            try:
                return solution(*a)
            finally:
                spent += (time.process_time() - t) * 1000

        # Reads of a list are counted by the function's own module, so it keeps that.
        timed.__globals__.update({k: v for k, v in solution.__globals__.items() if k in ("ListNode", "TreeNode")})
        try:
            run.check_case(problem, {**case, "visible": True}, timed)
        except AssertionError as e:
            bad.append(f"the solution fails {case['id']}: {str(e)[:200]}")
        worst = max(worst, (spent, case["id"]))
    if worst[0] > limit / 2:
        bad.append(f"note: the solution needs {worst[0]:.0f} of {limit:.0f} ms for {worst[1]}")
    after = HERE / name / "afterwards.md"
    if after.is_file():
        text = after.read_text()
        n = len(re.findall(r"^<summary>.+</summary>$", text, re.M))
        if not 2 <= n <= 3 or text.count("<details>") != n or text.count("</details>") != n:
            bad.append(f"afterwards.md has {n} questions")
    return bad


# Classes that are an answer. They are not called the way the problem's function is, so they cannot be tried like one.
CLASSES = {
    "min-stack-simulation": ["MinStack"],
    "queue-with-two-stacks": ["TwoStackQueue"],
    "running-median": ["RunningMedian"],
    "sliding-window-median": ["WindowMedian"],
    "implement-trie": ["Trie"],
    "count-words-with-prefix": ["CountTrie"],
    "stream-of-characters": ["StreamChecker"],
    "browser-history": ["BrowserHistory"],
    "hit-counter": ["HitCounter", "HitCounterBuckets"],
    "time-based-key-value-store": ["TimeMap"],
    "snapshot-array": ["SnapshotArray"],
    "lru-cache": ["LRUCache", "LRUShort"],
    "lfu-cache": ["LFUCache"],
    "fenwick-tree": ["Fenwick"],
    "range-add-point-query": ["RangeAddPointQuery"],
    "segment-tree-minimum": ["MinSegTree", "RecMinTree"],
    "sparse-table": ["SparseTable"],
    "union-find-operations": ["UnionFind"],
}


def theory(folder: Path, want: str) -> tuple[list[str], list[str]]:
    """The Python of a chapter's theory: what comes before the section that a problem names, and what stands in it."""
    before, inside, level, code, block = [], [], 0, "", []
    for line in (folder.parents[1] / "theory.md").read_text().split("\n"):
        if line.startswith("```"):
            if code == "python":
                (inside if level else before).append("\n".join(block))
            code, block = ("" if code else line[3:].split(" ")[0] or "text"), []
        elif code:
            block.append(line)
        elif m := re.match(r"(#+) +(.*)", line):
            name = re.sub(r"[^\w -]", "", re.sub(r"^[\d.]+\s+", "", m[2]).lower()).strip().replace(" ", "-")
            level = len(m[1]) if name == want else 0 if len(m[1]) <= level else level
    return before, inside


def too_long(*_):
    raise TimeoutError


def solves(name: str, folder: str, runtime: str) -> list[str]:
    """The functions in the theory of a problem that are the answer to it, whatever they are called."""
    d, run = Path(folder), load(Path(runtime), "cases_runtime")
    problem, page = json.loads((d / "problem.json").read_text()), (d / "README.md").read_text()
    if not (m := re.search(r"^theory: *['\"]?([\w-]+)", page, re.M)):
        return []
    before, inside = theory(d, m[1])
    names = [p["name"] for p in problem["function"]["params"]]
    small = [c for c in problem["cases"] if "expected" in c and "$gen" not in json.dumps(c["input"]) and not c.get("perf")]
    world: dict = {}
    signal.signal(signal.SIGALRM, too_long)
    for text in before:
        with contextlib.suppress(Exception), contextlib.redirect_stdout(io.StringIO()):
            exec(text, world)
    found = [c for c in CLASSES.get(name.removeprefix("sheet-"), []) if any(re.search(rf"^class {c}\b", t, re.M) for t in inside)]
    for text in inside:
        with contextlib.suppress(Exception), contextlib.redirect_stdout(io.StringIO()):
            exec(text, world)
        for f in re.findall(r"^def (\w+)", text, re.M):
            for order in itertools.permutations(names) if len(names) < 4 else [names]:

                def answers(case, f=f, order=order):
                    # The names of the parameters are the problem's, in the order of the theory.
                    scope = {k: v for k, v in world.items() if k in ("ListNode", "TreeNode")} | {"_f": world.get(f)}
                    exec(f"def g({', '.join(names)}): return _f({', '.join(order)})", scope)
                    args = {k: run._materialize(v) for k, v in copy.deepcopy(case["input"]).items()}
                    with contextlib.redirect_stdout(io.StringIO()):
                        got = run.call_fn(problem, scope["g"], args)
                    return run._same(run._canon(got), case["expected"], problem.get("compare", "exact"), 1e-9)

                try:
                    signal.alarm(2)  # what is too slow for the small ones is no answer
                    if len(small) > 3 and all(answers(c) for c in small):
                        found.append(f)
                        break
                except Exception:  # noqa: BLE001, S112
                    continue
                finally:
                    signal.alarm(0)
    return sorted(set(found))


def one(job: tuple[str, str, str], what: str = "--one") -> tuple[str, list[str]]:
    """In a process of its own: a solution may define anything, and may be slow."""
    try:
        r = subprocess.run([sys.executable, __file__, what, *job], capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return job[0], ["it did not end within 90 seconds"]
    return job[0], json.loads(r.stdout.splitlines()[-1]) if r.returncode == 0 else [r.stderr.strip()[-400:]]


if __name__ == "__main__":
    if sys.argv[1:2] in (["--one"], ["--solves"]):
        print("\n" + json.dumps((look if sys.argv[1] == "--one" else solves)(*sys.argv[2:])))
        sys.exit()
    with tempfile.TemporaryDirectory() as d:
        dirs = unpack(d)
        if sys.argv[1:2] == ["--given"]:
            with cf.ThreadPoolExecutor(8) as pool:
                all_ = pool.map(functools.partial(one, what="--solves"), [(n, str(dirs[n]), str(Path(d, RUNTIME))) for n in dirs])
                given = {n: found for n, found in all_ if found and " " not in found[0]}
            (HERE / "given.json").write_text(json.dumps(given, indent=1) + "\n")
            print(f"{len(given)} of {len(dirs)} have the answer in their theory")
            sys.exit()
        names = sys.argv[1:] or list(dirs)
        worst = 0
        with cf.ThreadPoolExecutor(4) as pool:
            for name, bad in pool.map(one, [(n, str(dirs[n]), str(Path(d, RUNTIME))) for n in names]):
                worst |= any(not b.startswith("note: ") for b in bad)
                if bad or sys.argv[1:]:
                    print(name + "".join("\n    " + b for b in bad or ["is right"]), flush=True)
        print(f"{len(names)} looked at")
    sys.exit(worst)
