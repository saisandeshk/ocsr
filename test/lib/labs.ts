// The course of lamps (material.ts) with three labs, and a small stand-in for labkit, the courses' own program: the same names, and as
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
  [kit + "workspace.py"]: `import json, shutil, subprocess, sys, tomllib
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
            g = t.get("target", {})
            return N(id=i, title=t["title"], kind=t["kind"], part=t["part"], dir=f.parent, handout=N(target=t["handout"]["target"]), finals=N(max=2),
                     target=N(metric=g.get("metric"), threshold=g.get("threshold"), higher_is_better=True, families=[]), budget_dict=lambda: t.get("budgets", {}))
    raise WorkspaceError(f"no lab with ID {i!r}")
class Board:
    file = property(lambda self: paths.lab_home() / ".lab/board.json")
    rows = property(lambda self: json.loads(self.file.read_text()))
    def add(self, **r):  # in one step, as a database does it: the desk may be reading just now
        rows = self.rows; new = self.file.with_suffix(".new")
        new.write_text(json.dumps([*rows, {"id": len(rows) + 1, "started": "2026-01-02T03:04:05Z", "seconds": 1.0, "visible": None, "heldback": None, "budgets": "{}", "details": "{}", **r}])); new.replace(self.file)
    def attempts(self, i): return [r for r in self.rows if r["lab"] == i]
    def families_of(self, n): return []
    def has_pass(self, i, action): return any(r["action"] == action and r["status"] == "pass" for r in self.attempts(i))
    def finals_used(self, i): return sum(r["action"] == "final" for r in self.attempts(i))
    def unlocked(self, i): return False
    def revealed(self, i): return (paths.lab_home() / f".lab/revealed-{i}").exists()
def scoreboard(): return Board()
def lab_folder(x): return paths.lab_home() / "labs" / x.id
def deciding_action(x): return "final" if x.kind == "metric" else "submit"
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
  [kit + "cli.py"]: `import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from labkit import paths, workspace
def suite(x, name):
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(workspace.lab_folder(x), Path(d, "target")); shutil.copytree(x.dir / "tests" / name, Path(d, "tests"))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=d, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(Path(d, "target"))})
    failed = r.stdout.count("FAILED ")
    return {"passed": len(list((x.dir / "tests" / name).glob("*.py"))[0].read_text().split("def test_")) - 1 - failed, "failed": failed, "errored": 0, "skipped": 0}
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
    if a[0] == "submit" and x.kind == "build":
        v, h = suite(x, "visible"), suite(x, "heldback"); ok = not v["failed"] and not h["failed"]
        board.add(lab=x.id, action="submit", status="pass" if ok else "fail", visible=1.0, heldback=1.0, details=json.dumps({"visible": v, "heldback": h, "code": (workspace.lab_folder(x) / "row.py").read_text()}))
        print(f"visible tests: passed {v['passed']}"); return 0 if ok else 1
    if x.kind == "metric":
        time.sleep(0.4); good = "bright" in (workspace.lab_folder(x) / "solution.py").read_text()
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
  // Not one of ours: its file says nothing that the desk knows.
  [code + "labs/zz-broken/lab.toml"]: "schema = 1\n",
};
/** `sources` of a config.json. */
export function withLabs() {
  const m = material();
  for (const [f, text] of Object.entries(files)) {
    const to = join(m.courses.path, f);
    mkdirSync(dirname(to), { recursive: true });
    writeFileSync(to, text);
  }
  return m;
}
