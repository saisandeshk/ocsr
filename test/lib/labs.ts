// The course of lamps (material.ts) with labs of every kind, and a small stand-in for labkit, the courses' own program: the same names, and as
// much behind them as the desk asks for. What is hidden is hidden in the material here, and not encrypted.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { material } from "./material.ts";

const code = "courses/computer-systems/code/";
const kit = code + "labkit/src/labkit/";
const toml = (id: string, title: string, kind: string, part: number, lesson: string, more: string) =>
  `schema = 1\nid = "${id}"\nslug = "x"\ntitle = "${title}"\nkind = "${kind}"\npart = ${part}\nlesson = "${lesson}"   # where it opens\n\n${more}`;
const files: Record<string, string> = {
  [kit + "__init__.py"]: "",
  [kit + "paths.py"]: `import os
from pathlib import Path
def code_dir(): return Path(os.environ["BMS_CODE"])
def lab_home(): return Path(os.environ["LAB_HOME"])
`,
  [kit + "workspace.py"]: `import json, shutil, subprocess, sys, time, tomllib
from types import SimpleNamespace as N
from labkit import paths
class WorkspaceError(Exception):
    def __init__(self, message, status=2): super().__init__(message); self.status = status
def init(home):
    home.mkdir(); subprocess.run(["git", "init", "-q", str(home)], check=True)
    for d in ("labs", ".lab", "src/forge", "tests"): (home / d).mkdir(parents=True)
    (home / "pyproject.toml").write_text(""); (home / ".gitignore").write_text(".lab/\\n"); (home / ".lab/board.json").write_text("[]")
def find(i):
    for f in sorted((paths.code_dir() / "labs").glob("*/lab.toml")):
        t = tomllib.loads(f.read_text())
        if t["id"] == i:
            g, c = t.get("target", {}), t.get("tests", {})
            return N(id=i, title=t["title"], kind=t["kind"], part=t["part"], dir=f.parent, handout=N(target=t["handout"]["target"]), finals=N(max=2),
                     tests=N(regression=c.get("regression", ""), min_regression_failures=c.get("min_regression_failures", 0), original=c.get("original", ""), timeout=c.get("timeout", 60)),
                     open=N(assessment=t.get("open", {}).get("assessment", "")),
                     target=N(metric=g.get("metric"), threshold=g.get("threshold"), higher_is_better=True, families=[]), budget_dict=lambda: t.get("budgets", {}))
    raise WorkspaceError(f"no lab with ID {i!r}")
class Board:
    file = property(lambda self: paths.lab_home() / ".lab/board.json")
    rows = property(lambda self: json.loads(self.file.read_text()))
    def add(self, **r):  # in one step, as a database does it: the desk may be reading just now
        rows = self.rows; new = self.file.with_suffix(".new")
        new.write_text(json.dumps([*rows, {"id": len(rows) + 1, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": 1.0, "visible": None, "heldback": None, "budgets": "{}", "details": "{}", **r}])); new.replace(self.file)
    def attempts(self, i): return [r for r in self.rows if r["lab"] == i]
    def families_of(self, n): return []
    def has_pass(self, i, action): return any(r["action"] == action and r["status"] == "pass" for r in self.attempts(i))
    def finals_used(self, i): return sum(r["action"] == "final" for r in self.attempts(i))
    def unlocked(self, i):  # with .lab/slow, who only asks where a lab stands hears it late
        if sys.argv[1:2] == ["state"] and (paths.lab_home() / ".lab/slow").exists(): time.sleep(0.4)
        return False
    def revealed(self, i): return (paths.lab_home() / f".lab/revealed-{i}").exists()
def scoreboard(): return Board()
def lab_folder(x): return paths.lab_home() / "labs" / x.id
def deciding_action(x): return {"metric": "final", "open": "grade"}.get(x.kind, "submit")
def unlock_refusal(x, board): return None if board.has_pass(x.id, deciding_action(x)) else "the solution unlocks after you pass it"
def reveal_refusal(x, board):
    tried = [json.loads(r["details"]) for r in board.attempts(x.id) if r["action"] == "submit"]
    if not tried or not tried[-1].get("heldback", {}).get("failed"): return "no held-back test failed"
    return None if len({d["code"] for d in tried if d["heldback"]["failed"]}) > 1 else "change something, and submit it once more"
def start(x, force):
    to = lab_folder(x)
    if to.exists() and not force: raise WorkspaceError(f"labs/{x.id} already exists")
    shutil.copytree(x.dir / "handout", to, dirs_exist_ok=True)
    shutil.copy2(x.dir / "README.md", to / "README.md")
`,
  [kit + "kinds/__init__.py"]: "",
  [kit + "kinds/open.py"]: `from types import SimpleNamespace as N
from labkit import workspace
def load_rubric(x): return N(items=["R1", "R2"], max_points=4, pass_line=lambda: 2.8)
def read_assessment(x, rubric):
    there = (workspace.lab_folder(x) / x.open.assessment).read_text()
    return N(scores={r: 1 for r in rubric.items if f"\\n{r} = " in there})
`,
  [kit + "cli.py"]: `import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from labkit import paths, workspace
from labkit.kinds import open as judged
KEEPS = True  # what it said with an attempt, and what is wrong with one's own tests
def run(tests, target):
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(target, Path(d, "target")); shutil.copytree(tests, Path(d, "tests"))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "tests"], cwd=d, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(Path(d, "target"))})
    return {how: {n.split(" - ")[0] for n in re.findall(f"^{how} (.*)$", r.stdout, re.M)} for how in ("PASSED", "FAILED", "ERROR")}
def suite(x, name):
    r = run(x.dir / "tests" / name, workspace.lab_folder(x))
    return {"passed": len(r["PASSED"]), "failed": len(r["FAILED"]), "errored": len(r["ERROR"]), "skipped": 0, **({"unloaded": sum("::" not in n for n in r["ERROR"])} if KEEPS else {})}
def own(x):
    mine = workspace.lab_folder(x) / x.tests.regression
    if not mine.is_dir(): return None, {}
    was, now = run(mine, x.dir / x.tests.original), run(mine, workspace.lab_folder(x))
    good = (was["FAILED"] | was["ERROR"]) & now["PASSED"]
    return len(good), {n.removeprefix("tests/"): "passes on the original too" if n in now["PASSED"] else "fails on your fix" for n in sorted((now["PASSED"] | now["FAILED"]) - good)}
def main(a):
    x = workspace.find(a[1]); board = workspace.scoreboard()
    try:
        if a[0] == "start": workspace.start(x, "--force" in a); print("started"); return 0
        if a[0] == "unlock":
            why = workspace.unlock_refusal(x, board)
            if why: raise workspace.WorkspaceError(why, 4)
            shutil.copytree(x.dir / "solution", workspace.lab_folder(x) / "solution", dirs_exist_ok=True); return 0
        if a[0] == "reveal":
            why = workspace.reveal_refusal(x, board)
            if why: raise workspace.WorkspaceError(why, 4)
            if not suite(x, "heldback")["failed"]: print("every held-back test passes now"); return 0
            (paths.lab_home() / f".lab/revealed-{x.id}").touch(); print("held-back tests that fail, by name:\\n  tests/heldback/test_more.py::test_a_long_row[40]\\nwhat they do stays sealed"); return 0
    except workspace.WorkspaceError as e: print(f"error: {e}"); return e.status
    if a[0] in ("test", "submit") and x.kind in ("build", "fix"):
        v = suite(x, "visible"); h = suite(x, "heldback") if a[0] == "submit" else None; need = x.tests.min_regression_failures
        bad = any(c["failed"] or c["errored"] for c in (v, h) if c); details = {"visible": v}; lines = [f"visible tests: passed {v['passed']}"]; status = "fail" if bad else "pass"
        if h: details |= {"heldback": h, "code": "".join(p.read_text() for p in sorted(workspace.lab_folder(x).glob("*.py")))}
        if h and need:
            got, idle = own(x)
            if got is None: status = "error"; lines.append(f"error: no regression tests: labs/{x.id}/{x.tests.regression}/ does not exist")
            else:
                details |= {"regression_catching": got, "regression_needed": need, **({"regression_idle": idle} if KEEPS else {})}; lines.append(f"regression tests: {got} fail on the original and pass on your fix (need {need})")
                if got < need: status = "fail"
        said = "\\n".join([*lines, f"result: {status}"])
        board.add(lab=x.id, action=a[0], status=status, visible=1.0, heldback=1.0 if h else None, details=json.dumps({**details, **({"said": said} if KEEPS else {"message": lines[-1].removeprefix("error: ")} if status == "error" else {})}))
        print(said); return 0 if status == "pass" else 1
    if x.kind == "open":
        if a[0] == "submit": print(f"Lab {x.id} is an Open lab: use \`lab grade {x.id}\`"); return 2
        there = (workspace.lab_folder(x) / "report.md").read_text(); long = len(there.split()) > 5
        mine = judged.read_assessment(x, judged.load_rubric(x)).scores
        checks = [["a title", there.startswith("# "), "report.md begins with no title"], ["a report", long, "it has less than six words"]]; problems = [f"{r}: not scored" for r in ("R1", "R2") if r not in mine]
        ok = all(c[1] for c in checks) and (a[0] == "test" or not problems)
        board.add(lab=x.id, action=a[0], status="pass" if ok else "fail", details=json.dumps({"checks": checks, **({"problems": problems, "points": sum(mine.values()), "max_points": 4, "pass_line": 2.8} if a[0] == "grade" else {})}))
        print("automatic checks:\\n" + "\\n".join(f"  [{'pass' if ok else 'FAIL'}] {n}" for n, ok, _ in checks)); return 0 if ok else 1
    if x.kind == "metric":
        time.sleep(0.4); there = (workspace.lab_folder(x) / "solution.py").read_text(); good = "bright" in there
        if "forever" in there: subprocess.Popen([sys.executable, "solution.py"], cwd=workspace.lab_folder(x), start_new_session=True).wait()  # a session of its own, as labkit does it
        if "raise" in there:
            said = "error: fit failed: ValueError: no lamp\\n  File \\"solution.py\\", line 1\\nresult: error"; print(said)
            board.add(lab=x.id, action=a[0], status="error", details=json.dumps({"message": "fit failed: ValueError: no lamp", "said": said})); return 2
        if a[0] == "final" and board.finals_used(x.id) >= 2: print("no finals left for 01B: this lab allows 2"); return 4
        board.add(lab=x.id, action=a[0], status="pass" if good else "fail", visible=0.9 if good else 0.2, heldback=0.8 if good and a[0] == "final" else None, budgets=json.dumps({"fit_seconds": 1.5}))
        print("score"); return 0
    print("error: nothing to do"); return 1
`,
  [code + "labs/01a-row/lab.toml"]: toml(
    "01A",
    "A Row that Counts",
    "build",
    1,
    "1.1",
    `[handout]\ncopy = ["handout"]\ntarget = "lab"\n\n[tests]\nvisible = "tests/visible"\ntimeout = 60\n`,
  ),
  [code + "labs/01a-row/README.md"]:
    "# Lab 1A: A Row that Counts\n\nYou write `row(n)`.\n\n## The task\n\nSee [the first lesson](../../../part-01-counting-letters.md#a-row-of-lamps). Write it in `labs/01A/row.py`.\n\n## Commands\n\n```text\nlab start 01A\n```\n\n## About the hidden ones\n\nThey ask for longer rows.\n",
  [code + "labs/01a-row/handout/row.py"]:
    'def row(n):\n    """A row of n lamps, all on."""\n    raise NotImplementedError\n',
  [code + "labs/01a-row/handout/look.py"]:
    "import row\ntry:\n    print(row.row(3))\nexcept NotImplementedError:\n    print('not yet')\n",
  [code + "labs/01a-row/tests/visible/test_row.py"]:
    'from pathlib import Path\n\nfrom row import row\n\n\ndef test_no_lamp_at_all():\n    assert row(0) == ""\n\n\ndef test_three_lamps():\n    assert row(3) == "***"\n\n\ndef test_the_code_lies_where_labkit_puts_it():\n    assert (Path.cwd() / "target" / "row.py").is_file()\n',
  [code + "labs/01a-row/tests/heldback/test_more.py"]:
    'from row import row\n\n\ndef test_a_long_row():\n    assert row(100) == "*" * 100\n',
  [code + "labs/01a-row/solution/row.py"]: 'def row(n):\n    return "*" * n\n',
  [code + "labs/01a-row/solution/WHY.md"]: "# Why\n\nA string can be multiplied.\n",
  [code + "labs/01b-light/lab.toml"]: toml(
    "01B",
    "Enough Light",
    "metric",
    1,
    "1.2",
    `[handout]\ncopy = ["handout"]\ntarget = "lab"\n\n[entry]\nmodule = "solution"\n\n[target]\nmetric = "light"\nthreshold = 0.5\n\n[budgets]\nfit_seconds = 3.0\n`,
  ),
  [code + "labs/01b-light/README.md"]:
    "# Lab 1B: Enough Light\n\nMake it bright.\n\n## The task\n\nChange `solution.py`.\n",
  [code + "labs/01b-light/handout/solution.py"]: "light = 'dim'\n",
  [code + "labs/01c-dark/lab.toml"]: toml(
    "01C",
    "A Lamp that Stays Dark",
    "fix",
    1,
    "1.2",
    `[handout]\ncopy = ["handout"]\ntarget = "lab"\n\n[tests]\nvisible = "tests/visible"\noriginal = "before"\nregression = "regression_tests"\nmin_regression_failures = 2\ntimeout = 60\n`,
  ),
  [code + "labs/01c-dark/README.md"]:
    "# Lab 1C: A Lamp that Stays Dark\n\nTwo mistakes are in `switch.py`.\n\n## What you fix\n\nMend `switch.py`, and write a test for each mistake in `regression_tests/`.\n",
  [code + "labs/01c-dark/handout/switch.py"]:
    "def on(lamp):\n    return lamp == 'on '\n\n\ndef turn(lamp):\n    return 'off'\n",
  [code + "labs/01c-dark/handout/regression_tests/README.md"]:
    "One test for each mistake, in files called `test_*.py`.\n",
  [code + "labs/01c-dark/before/switch.py"]:
    "def on(lamp):\n    return lamp == 'on '\n\n\ndef turn(lamp):\n    return 'off'\n",
  [code + "labs/01c-dark/tests/visible/test_switch.py"]:
    "from helpers import lit\n\n\ndef test_a_lamp_that_is_on():\n    assert lit('on') is True\n",
  [code + "labs/01c-dark/tests/visible/helpers.py"]: "from switch import on\n\n\ndef lit(lamp):\n    return on(lamp)\n",
  [code + "labs/01c-dark/tests/heldback/test_more.py"]:
    "from switch import turn\n\n\ndef test_it_can_be_turned_on():\n    assert turn('off') == 'on'\n",
  [code + "labs/01c-dark/solution/switch.py"]:
    "def on(lamp):\n    return lamp == 'on'\n\n\ndef turn(lamp):\n    return 'off' if on(lamp) else 'on'\n",
  [code + "labs/01d-count/lab.toml"]: toml(
    "01D",
    "Count the Lamps",
    "build",
    1,
    "1.2",
    `[handout]\ncopy = ["handout"]\ntarget = "lab"\n\n[tests]\nvisible = "tests/visible"\ntimeout = 60\n`,
  ),
  [code + "labs/01d-count/README.md"]:
    "# Lab 1D: Count the Lamps\n\n## The task\n\nWrite the question in `lamps.sql`. `ask.py` asks it.\n",
  [code + "labs/01d-count/handout/ask.py"]:
    "# Asks what is in lamps.sql. You do not need to change this file.\nimport sqlite3\nfrom pathlib import Path\n\n\ndef ask():\n    db = sqlite3.connect(':memory:')\n    db.executescript('create table lamps (lit int); insert into lamps values (1), (0), (1)')\n    return db.execute(Path(__file__).with_name('lamps.sql').read_text()).fetchone()[0]\n",
  [code + "labs/01d-count/handout/lamps.sql"]: "-- How many lamps are lit?\nselect 0;\n",
  [code + "labs/01d-count/tests/visible/test_count.py"]:
    "from ask import ask\n\n\ndef test_two_lamps_are_lit():\n    assert ask() == 2\n",
  [code + "labs/01d-count/tests/heldback/test_more.py"]: "def test_nothing_more():\n    pass\n",
  [code + "labs/01e-report/lab.toml"]: toml(
    "01E",
    "A Report on Light",
    "open",
    1,
    "1.2",
    `[handout]\ncopy = ["handout"]\ntarget = "lab"\n\n[open]\nrubric = "rubric.md"\nassessment = "scores.toml"\n`,
  ),
  [code + "labs/01e-report/README.md"]:
    "# Lab 1E: A Report on Light\n\n## What you write\n\n`report.md`: what you saw, and `notes.md`.\n",
  [code + "labs/01e-report/handout/report.md"]: "Nothing yet\n",
  [code + "labs/01e-report/handout/notes.md"]: "# Notes\n",
  [code + "labs/01e-report/handout/scores.toml"]: "# R1 = 1\n# R2 = 1\n",
  // Not one of ours: its file says nothing that the desk knows.
  [code + "labs/zz-broken/lab.toml"]: "schema = 1\n",
};
/** `sources` of a config.json. `old`: with a labkit from before it kept what it said. */
export function withLabs({ old = false } = {}) {
  const m = material();
  for (const [f, text] of Object.entries(files)) {
    const to = join(m.courses.path, f);
    mkdirSync(dirname(to), { recursive: true });
    writeFileSync(to, old ? text.replace("KEEPS = True", "KEEPS = False") : text);
  }
  return m;
}
