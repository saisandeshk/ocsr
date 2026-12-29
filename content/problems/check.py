#!/usr/bin/env python3
"""Tries the problems that were worked over for this desk: content/problems/<name>/ in place of TrenTorch's own files.

    python content/problems/check.py                 # all of them
    python content/problems/check.py NAME…           # these
    python content/problems/check.py --list PREFIX   # what there is in TrenTorch under a folder, and which of it is done

For each: the page has its parts, its examples print what it says, the solution passes the new tests and TrenTorch's own, the
starter does not pass, and the problems that build on the solution still work. TrenTorch is read from git (TRENTORCH, its branch
TrenTorch-Web-Dev). Needs a Python with pytest and what the problems import.
"""

import ast
import concurrent.futures as cf
import functools
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("TRENTORCH", Path.home() / "Resources/TrenTorch"))
REF = os.environ.get("TRENTORCH_REF", "origin/TrenTorch-Web-Dev")
BASE = "TrenTorch_Web/data/app_data/"
LOAD = '''import importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent
def load_solution(ref):
    own = ref == "%s" or ref.endswith(".py") or "/" in ref
    path = HERE / "solution.py" if own else HERE / "_solutions" / f"{ref}.py"
    spec = importlib.util.spec_from_file_location("solution" if own else "_solution_" + ref.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
'''

# The same for a query, as server/modules/content/problem.ts gives it.
SQL = '''from pathlib import Path
import pytest, sql_runtime
@pytest.fixture
def sql():
    here = Path(__file__).resolve().parent
    context = sql_runtime.SqlContext((here / "schema.sql").read_text(), (here / "solution.sql").read_text())
    yield context
    context.close()
'''
SHOW = """import re, sys, sql_runtime
c = sql_runtime.SqlContext(open("schema.sql").read(), open("solution.sql").read())
print(c.error or re.sub(r"\\n[^\\n]*sec\\)$", "", sql_runtime.render_table(c.columns, c.rows, 0)))
"""


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout


@functools.cache
def problems() -> dict[str, str]:
    """name → its folder in TrenTorch"""
    files = git("ls-tree", "-r", "--name-only", REF, BASE).splitlines()
    dirs = {f[: -len("/README.md")] for f in files if f.endswith("/README.md")} & {f[: -len("/starter.py")] for f in files if f.endswith("/starter.py")}
    out: dict[str, str] = {}
    for line in git("grep", "-E", "^name: ", REF, "--", BASE).splitlines():
        m = re.match(rf"{re.escape(REF)}:(.+)/README\.md:name: *['\"]?([\w.-]+)", line)
        if m and m[1] in dirs:
            # The second of a name is called after its folder, as in the desk.
            out[m[2] if m[2] not in out else re.sub(r"^\d+-", "", m[1].rsplit("/", 1)[1])] = m[1]
    return out


def beside(name: str) -> str | None:
    """Next to which problem one stands that TrenTorch does not have, as the head of its page says, or in which set of ours."""
    sets = HERE / "sets.yaml"
    if name not in problems() and sets.is_file():
        for part in re.split(r"^(?=[\w-]+:)", sets.read_text(), flags=re.M):
            if re.search(rf"[\[\s,]{re.escape(name)}[\],\s]", part):
                return part.split(":")[0]
    page = HERE / name / "README.md"
    m = re.search(r"^beside: *([\w-]+)$", page.read_text(), re.M) if name not in problems() and page.is_file() else None
    return m[1] if m and m[1] in problems() else None


@functools.cache
def theirs(name: str, file: str) -> str | None:
    try:
        return git("show", f"{REF}:{problems()[name]}/{file}")
    except (subprocess.CalledProcessError, KeyError):
        return None


def text(name: str, file: str) -> str | None:
    ours = HERE / name / file
    return ours.read_text() if ours.is_file() else theirs(name, file)


@functools.cache
def users(name: str) -> list[str]:
    """The problems whose files load the solution of this one."""
    try:
        hits = git("grep", "-lE", rf"load_solution\(\s*[\"']{re.escape(name)}[\"']", REF, "--", BASE)
    except subprocess.CalledProcessError:
        return []
    dirs = {h.split(":", 1)[1].rsplit("/", 1)[0] for h in hits.splitlines()}
    # One that was written anew may stand on its own feet now.
    still = lambda n: any(re.search(rf"load_solution\(\s*[\"']{re.escape(name)}[\"']", text(n, f) or "") for f in ("solution.py", "tests.py"))
    return sorted(n for n, d in problems().items() if d in dirs and n != name and still(n))


def tables(name: str) -> str | None:
    """The tables of a problem that asks for a query, or None for one in Python."""
    m = re.match(r"-- @schema\s*\n(.*?)-- @query", text(name, "starter.py") or "", re.S)
    return m[1] if m else None


def lay(at: Path, name: str, solution: str, tests: str) -> None:
    """A folder in which these tests run against this solution, with the finished solutions that they build on."""
    if schema := tables(name):
        files = {"schema.sql": schema, "solution.sql": solution.split("-- @query")[-1], "tests.py": tests, "conftest.py": SQL}
        files["sql_runtime.py"] = git("show", f"{REF}:TrenTorch_Web/processes/code-execution/sql-runtime.py")
        for file, content in files.items():
            (at / file).write_text(content)
        return
    (at / "solution.py").write_text(solution)
    (at / "tests.py").write_text(tests)
    (at / "_load.py").write_text(LOAD % name)
    todo, seen = [solution, tests], {name}
    while todo:
        for other in re.findall(r"load_solution\(\s*[\"']([\w-]+)[\"']\s*\)", todo.pop()):
            if other not in seen:
                seen.add(other)
                more = text(other, "solution.py") or ""
                (at / "_solutions").mkdir(exist_ok=True)
                (at / "_solutions" / f"{other}.py").write_text(more)
                todo.append(more)


def run(name: str, solution: str, tests: str) -> tuple[int, int, str]:
    """How many tests passed and failed, and the first thing that was said."""
    with tempfile.TemporaryDirectory() as top:
        d = Path(top, "a/b/c")  # some of TrenTorch's own tests look four folders up
        d.mkdir(parents=True)
        lay(d, name, solution, tests)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg"}
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests.py"], cwd=d, env=env, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            return 0, 1, "it did not end within 180 seconds"
    n = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|error)", r.stdout.splitlines()[-1] if r.stdout else "")}
    said = next((l for l in r.stdout.splitlines() if l.startswith(("E  ", "FAILED", "ERROR"))), "")
    # 0: all passed, 1: some failed. Anything else is a run that broke off, and its last line speaks of those only that had their turn.
    if r.returncode not in (0, 1) or not n:
        return n.get("passed", 0), n.get("failed", 0) + n.get("error", 0) + 1, said.strip() or f"the run broke off with the exit code {r.returncode}"
    return n.get("passed", 0), n.get("failed", 0) + n.get("error", 0), said.strip()


def examples(name: str, page: str, solution: str) -> list[str]:
    """Each ```python block that is followed by a ```text output block: its last expression, printed, is that output."""
    bad = []
    if tables(name):
        want = re.search(r"^### Example$.*?```text output\n(.*?)```", page, re.S | re.M)
        with tempfile.TemporaryDirectory() as d:
            lay(Path(d), name, solution, "")
            got = subprocess.run([sys.executable, "-c", SHOW], cwd=d, capture_output=True, text=True, timeout=60)
        if not want or want[1].rstrip() != got.stdout.rstrip():
            bad.append(f"the query gives\n{got.stdout or got.stderr[-300:]}")
        return bad
    found = re.findall(r"```python[^\n]*\n((?:(?!```).)*)```\s*```text output\n(.*?)```", page, re.S)
    if not found and text(name, "tests.py"):
        bad.append("no example with its output that can be run")
    for code, want in found:
        # The example gets a namespace of its own: it may use any name, also those of this little program.
        body = "import ast\nsrc = " + repr(code) + """
own = {}
exec('import numpy as np\\nfrom solution import *', own)
t = ast.parse(src)
last = t.body.pop() if t.body and isinstance(t.body[-1], ast.Expr) else None
exec(compile(t, 'x', 'exec'), own)
if last is not None:
    v = eval(compile(ast.Expression(last.value), 'x', 'eval'), own)
    if v is not None: print(v)
"""
        with tempfile.TemporaryDirectory() as d:
            lay(Path(d), name, solution, "")
            r = subprocess.run([sys.executable, "-c", body], cwd=d, capture_output=True, text=True, timeout=120)
        if r.returncode:
            bad.append(f"an example crashes: {r.stderr.strip()[-300:]}")
        elif r.stdout.rstrip() != want.rstrip():
            bad.append(f"an example prints {r.stdout.rstrip()[-300:] or r.stderr.strip()[-300:]!r}, the page says {want.rstrip()[:300]!r}")
    return bad


SHOUTED = {"SUMMA", "TRPO", "IPO", "JAX", "GPT", "CLIP", "REINFORCE", "RLOO", "GAE", "WSD", "EAGLE", "GPTQ", "AWQ", "OBQ", "OBS", "AVX", "LSUV", "XLA", "SHA", "PSI", "CUSUM", "JPEG", "AUC", "ROC", "LEGB", "MAD", "VGG", "AND", "OR", "NOT", "XOR", "SQL", "JOIN", "LEFT", "GROUP", "ORDER", "BY", "HAVING", "WITH", "COUNT", "SUM", "AVG", "MIN", "MAX", "OVER", "PARTITION", "LAG", "UNION", "CTE", "CUDA", "JSON", "ASCII", "HTML", "HTTP", "UTF", "NaN", "ReLU", "GELU", "LSTM", "ReLU", "ROUGE", "BLEU", "SELECT", "FROM", "WHERE", "NULL", "RLHF", "NDCG", "LIFO", "FIFO", "SIMD", "BERT", "CNN", "RNN", "GRU", "GPU", "CPU", "TPU", "RAG", "MLP", "SGD", "MSE", "KL", "PCA", "SVD", "BPE", "LRU", "BST", "DFS", "BFS", "ADAM", "MRR", "BLEU", "RMSE", "ELBO", "DDPM", "DDIM", "RMS", "ROPE", "ALIBI", "MOE", "LORA", "QLORA", "DPO", "PPO", "GRPO"}


def page_faults(name: str, page: str) -> list[str]:
    bad = []
    head = re.match(r"---\n(.*?)\n---\n", page, re.S)
    if not head or f"name: {name}\n" not in head[1] + "\n":
        bad.append("the head of the page does not name it")
    if head and not re.search(r"^difficulty: (Beginner|Intermediate|Advanced|Mastery)$", head[1], re.M):
        bad.append("no difficulty that the desk knows")
    for part in ("## Statement", "### Example", "### Rules", "### Hints", "## Explanation", "## Afterwards"):
        if not re.search(rf"^{part}s?$", page, re.M):
            bad.append(f"no {part}")
    prose = re.sub(r"```.*?```|`[^`\n]*`|\$\$.*?\$\$|\$[^$\n]*\$|^---\n.*?\n---\n", " ", page, flags=re.S)
    for w in sorted(set(re.findall(r"\b[A-Z]{3,}\b", prose)) - SHOUTED):
        bad.append(f"note: {w} in capitals")
    for w in re.findall(r"\b(simply|just|easy|easily|obvious(?:ly)?|of course|merely|straightforward|trivial(?:ly)?|crucial|leverage|seamless|delve|genuinely|this curriculum|this question|cross-part)\b", prose, re.I):
        bad.append(f"note: the word {w!r}")
    if re.search(r"\[\d\d-[\w/-]+\]", page):
        bad.append("a path of TrenTorch's folders stands in the text")
    for to in sorted(set(re.findall(r"\]\(([\w-]+)\)", page))):
        if to not in problems() and not (HERE / to).is_dir():
            bad.append(f"a link leads to {to}, which is no problem of the desk")
    pictures = {p.name for p in (HERE / name).glob("*.svg")}
    named = set(re.findall(r"!\[[^\]]+\]\(([\w-]+\.svg)\)", page))
    bad += [f"the picture {p} is not there" for p in sorted(named - pictures)] + [f"nothing shows the picture {p}" for p in sorted(pictures - named)]
    for line in re.findall(r"^.{85,}$", "\n".join(re.findall(r"```(?:python|text)[^\n]*\n(.*?)```", page, re.S)), re.M):
        bad.append(f"a line of {len(line)} characters in an example is cut off on the page: {line[:60]}…")
    return bad


def defs(program: str) -> set[str]:
    """The functions and classes that a program offers."""
    return set(re.findall(r"^(?:def|class) ([A-Za-z]\w*)", program, re.M))


def check(name: str) -> list[str]:
    if name not in problems() and not beside(name):
        return ["TrenTorch has no problem of this name, the page does not say `beside:` which one it stands, and no set in sets.yaml names it"]
    page, solution, starter, tests = (text(name, f) for f in ("README.md", "solution.py", "starter.py", "tests.py"))
    if not (HERE / name / "README.md").is_file():
        return ["there is no page for it here"]
    bad = page_faults(name, page)
    if tests is None:  # its cases are in problem.json, and the desk makes the tests of them
        return bad
    for case in re.findall(r"^def test_(\w+)\(", tests, re.M):
        if len(case.strip("_").split("_")) < 3:
            bad.append(f"the name of a test says too little: test_{case}")
    good, wrong, said = run(name, solution, tests)
    if wrong or not good:
        bad.append(f"the solution fails {wrong} of its tests: {said}")
    if "-- @schema" in solution:
        bad.append("the solution holds the tables as well, and the desk would make them twice")
    for file in ("solution.py", "starter.py"):
        for line in (text(name, file) if (HERE / name / file).is_file() else "").splitlines():
            if len(line) > 88:
                bad.append(f"a line of {file} does not fit into the editor beside the page: {line.strip()[:60]}…")
    try:
        ast.parse("" if tables(name) else starter)
    except SyntaxError as e:
        bad.append(f"the starter is not Python: {e}")
    p, f, _ = run(name, starter, tests)
    if not f or p > (p + f) * 0.4:
        bad.append(f"the starter passes {p} of {p + f} tests")
    other = not defs(starter) & defs(theirs(name, "starter.py") or "")
    if beside(name):
        pass
    elif other and not tables(name):
        bad.append("note: another task than TrenTorch's, with functions of its own")
        if users(name):
            bad.append(f"{', '.join(users(name))} build on the functions that it had")
    elif (HERE / name / "tests.py").is_file() or (HERE / name / "solution.py").is_file():
        if theirs(name, "tests.py"):
            p, f, said = run(name, solution, theirs(name, "tests.py"))
            if f:
                bad.append(f"note: the solution fails {f} of TrenTorch's own {p + f} tests: {said}")
        p, f, said = run(name, theirs(name, "solution.py") or "", tests)
        if f:
            bad.append(f"note: TrenTorch's own solution fails {f} of the new {p + f} tests: {said}")
        for u in users(name):
            if text(u, "tests.py"):
                p, f, said = run(u, text(u, "solution.py") or "", text(u, "tests.py") or "")
                if f:
                    bad.append(f"{u} builds on it, and fails {f} tests: {said}")
    return bad + examples(name, page, solution)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--list"]:
        for n, d in sorted(problems().items(), key=lambda x: x[1]):
            if d[len(BASE) :].startswith(args[1] if len(args) > 1 else ""):
                print("done" if (HERE / n / "README.md").is_file() else "    ", n.ljust(52), d[len(BASE) :])
        sys.exit()
    names = args or sorted(p.parent.name for p in HERE.glob("*/README.md"))
    worst = 0
    with cf.ThreadPoolExecutor(4) as pool:
        for name, bad in zip(names, pool.map(check, names)):
            real = [b for b in bad if not b.startswith("note: ")]
            worst |= bool(real)
            print(("FAIL " if real else "ok   ") + name + "".join("\n       " + b for b in bad))
    sys.exit(worst)
