"""Does one thing with labkit, the program `lab` of the courses, and says what came of it as one line of JSON.

    bridge.py home                          the workspace LAB_HOME, made where there is none yet
    bridge.py start 06A [again]             the handout into labs/06A
    bridge.py make 06A                      the files that are to be written and have gone since
    bridge.py forge 06A                     the course's forge as it is before that part, in place of one's own, which git keeps
    bridge.py test | submit | final | grade 06A
    bridge.py unlock 06A                    the solution into labs/06A/solution, when it may be read
    bridge.py reveal 06A                    the names of the hidden tests that fail, after a second try with other code
    bridge.py state 06A                     where it stands, with its attempts

It goes through labkit's own command wherever there is one, so that what is done here and in a terminal is the same. LAB_HOME, BMS_CODE
and PYTHONPATH are set by whoever starts it (modules/labs/index.ts).
"""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

said = os.fdopen(os.dup(1), "w")
os.dup2(2, 1)  # what anything else prints is no answer

from labkit import cli, paths, workspace  # noqa: E402


# The desk's Stop is labkit's Ctrl+C: it clears its folders away, and the attempt says that it was broken off.
signal.signal(signal.SIGTERM, signal.default_int_handler)


def lab(*args):
    """One `lab` command: what it printed, and how it ended."""
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        code = cli.main(list(args))
    return code, text.getvalue().strip()


def home():
    here = paths.lab_home()
    if (here / ".lab").is_dir():
        return {}
    here.mkdir(parents=True, exist_ok=True)
    # labkit wants an empty folder, and the desk keeps something of its own in every one.
    with tempfile.TemporaryDirectory(dir=here, prefix=".new-") as tmp:
        new = Path(tmp) / "ws"
        workspace.init(new)
        if not (paths.code_dir() / "forge").is_dir():  # a course without a library that grows
            for name in ("src", "tests", "pyproject.toml"):
                p = new / name
                shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
        for p in new.iterdir():
            if not (here / p.name).exists():
                p.rename(here / p.name)
    return {}


# The library that grows through the course. Whoever begins in the middle has not written what a lab builds on: then the course's own
# is there, as it is when that part begins (code/forge/stages/<part>.<lesson>).
def stage(it):
    root = paths.code_dir() / "forge" / "stages"
    names = sorted(p.name for p in root.iterdir() if re.fullmatch(r"\d\d\.\d\d", p.name)) if root.is_dir() else []
    before = [n for n in names if n < f"{it.part:02d}.00"]
    return root / before[-1] / "forge" if it.handout.target == "forge" and before else None


def print_of(folder):
    """What stands in a folder of code, in one number."""
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".so", ".o", ".pyc"):
            h.update(f"{p.relative_to(folder)}\0".encode() + p.read_bytes() + b"\0")
    return h.hexdigest()


def commit(message, *folders):
    """What these folders hold now, as a commit of the workspace: from then on its changes are what the learner has written."""
    who = ["-c", "user.name=forge learner", "-c", "user.email=learner@localhost"]
    if subprocess.run(["git", "config", "user.email"], cwd=paths.lab_home(), capture_output=True, check=False).stdout.strip():
        who = []
    run = lambda *a: subprocess.run(["git", *who, *a], cwd=paths.lab_home(), capture_output=True, check=False)  # noqa: E731
    run("add", "-A", "--", *folders)
    run("commit", "-q", "-m", message, "--", *folders)


def mine():
    """One's own library, and the note of what it was like when it came from the course."""
    return paths.lab_home() / "src" / "forge", paths.lab_home() / ".lab" / "forge-as-taken"


def untouched():
    """Whether nobody has written on the library yet."""
    forge, note = mine()
    first = paths.code_dir() / "forge" / "stages" / "00.00" / "forge"
    known = {"", print_of(first) if first.is_dir() else "", note.read_text().split()[-1] if note.is_file() else ""}
    return (print_of(forge) if forge.is_dir() else "") in known


def take_forge(it, only_if_untouched):
    """Puts the course's forge into src/. Returns the stage that was taken: "07.09"."""
    source, (forge, note) = stage(it), mine()
    if source is None or source.parent.name == "00.00":
        return None
    fresh = untouched()
    if only_if_untouched and not fresh or forge.is_dir() and print_of(forge) == print_of(source):
        return None
    if not fresh:
        commit(f"My forge, before the course's of stage {source.parent.name} takes its place", "src/forge")
    shutil.rmtree(forge, ignore_errors=True)
    shutil.copytree(source, forge, ignore=shutil.ignore_patterns("__pycache__"))
    note.write_text(f"{source.parent.name} {print_of(forge)}\n")
    commit(f"The course's forge, stage {source.parent.name}", "src/forge")
    return source.parent.name


@contextlib.contextmanager
def adding(it):
    """labkit puts files that are to be written into the library. As long as they are all that is new there, it is still the course's own."""
    forge, note = mine()
    fresh = it.handout.target == "forge" and untouched()
    yield
    if fresh and not untouched():
        note.write_text(f"{note.read_text().split()[0] if note.is_file() else '00.00'} {print_of(forge)}\n")
        commit(f"Lab {it.id}: where it is written", "src/forge")


def make(it):
    """The files that are to be written, where one is missing. A course may come with a labkit that does not know them."""
    if hasattr(workspace, "make_missing"):
        with adding(it):
            workspace.make_missing(it)


def spec(it):
    """What there is to reach, and what it may cost."""
    t = it.target
    # Only what trains or predicts is held to a budget. Tests have a limit of their own.
    spent = {k: v for k, v in it.budget_dict().items() if isinstance(v, (int, float)) and not k.startswith(("cores", "latency_p", "latency_b", "latency_r"))} if t.metric else {}
    out = {"finals": it.finals.max if it.kind == "metric" or t.metric else 0, "budgets": spent}
    if t.metric:
        bare = lambda m: m.split(":")[-1]  # noqa: E731
        gates = [{"metric": bare(g["metric"]), "min": g.get("min"), "max": g.get("max"), "each": bool(g.get("per_family"))} for g in getattr(t, "gates", [])]
        out["target"] = {"metric": bare(t.metric), "threshold": t.threshold, "higher": t.higher_is_better, "families": list(t.families), "gates": gates}
    if it.kind == "fix" and it.tests.min_regression_failures:
        out["own"] = own(it)
    if it.kind == "open":
        out["report"] = report(it)
    return out


def own(it):
    """The tests that a lab wants to have written: how many, where, how many there are, and the file that was written in last."""
    folder = workspace.lab_folder(it) / it.tests.regression
    files = [*folder.rglob("test_*.py"), *folder.rglob("*_test.py")]
    written = sum(len(re.findall(r"^\s*(?:async )?def test", p.read_text(errors="replace"), re.M)) for p in files)
    last = max(files, key=lambda p: p.stat().st_mtime, default=None)
    return {"need": it.tests.min_regression_failures, "folder": f"labs/{it.id}/{it.tests.regression}", "written": written, "file": last and str(last.relative_to(paths.lab_home()))}


def report(it):
    """One's own scores by the rubric, as they stand in the file for them now."""
    try:
        from labkit.kinds import open as judged

        rubric = judged.load_rubric(it)
        said = judged.read_assessment(it, rubric)
        return {"file": f"labs/{it.id}/{it.open.assessment}", "items": len(rubric.items), "scored": len(said.scores), "points": sum(said.scores.values()), "most": rubric.max_points, "line": rubric.pass_line()}
    except (ImportError, AttributeError, OSError):  # a labkit that does it in another way
        return None


def state(it):
    board = workspace.scoreboard()
    action = workspace.deciding_action(it)
    folder = workspace.lab_folder(it)
    refusal = workspace.unlock_refusal(it, board)
    # A course may come with a labkit from before it could show names.
    names = {"why": workspace.reveal_refusal(it, board), "seen": bool(board.revealed(it.id))} if hasattr(workspace, "reveal_refusal") else None
    rows = []
    for r in reversed(board.attempts(it.id)):
        d = json.loads(r["details"] or "{}")
        counts = {k: d[k] for k in ("visible", "heldback") if isinstance(d.get(k), dict)}
        said = d.get("said") or (f"error: {d['message']}" if d.get("message") else None)
        rows.append({
            "id": r["id"], "action": r["action"], "status": r["status"], "started": r["started"], "seconds": r["seconds"], "visible": r["visible"],
            "heldback": r["heldback"], "budgets": json.loads(r["budgets"] or "{}"), "counts": counts, "failed": d.get("failed_visible") or [],
            "families": [{"name": f["family"], "metric": f["metric"].split(":")[-1], "value": f["value"]} for f in board.families_of(r["id"])],
            "own": d.get("regression_catching"), "idle": d.get("regression_idle") or {},
            "checks": [{"name": c[0], "ok": bool(c[1]), "says": c[2] if len(c) > 2 else ""} for c in d.get("checks") or []], "problems": d.get("problems") or [],
            "points": {"got": d["points"], "most": d["max_points"], "line": d["pass_line"]} if "pass_line" in d else None,
            "claim": {k: d[k] for k in ("low", "high", "inside", "narrow")} if "inside" in d else None, "said": said,
        })  # fmt: skip
    return {
        "begun": folder.is_dir(), "passed": board.has_pass(it.id, action), "decides": action, "used": board.finals_used(it.id), "open": refusal is None,
        "why": refusal, "names": names, "unlocked": board.unlocked(it.id), "attempts": rows[:40], "stage": (s := stage(it)) and s.parent.name, **spec(it),
    }  # fmt: skip


def latest(it):
    """The number of its last attempt. What is refused leaves none."""
    rows = workspace.scoreboard().attempts(it.id)
    return rows[-1]["id"] if rows else None


def main(what, *rest):
    if what == "home":
        return home()
    it = workspace.find(rest[0])
    if what == "state":
        return state(it)
    if what == "start":
        again = rest[1:] == ("again",)
        if workspace.lab_folder(it).is_dir() and again:
            commit(f"Lab {it.id}, before its handout is put there again", f"labs/{it.id}")
        # The library comes first: the lab adds to it what is to be written.
        taken = take_forge(it, True)
        with adding(it):
            code, text = lab("start", it.id, *(["--force"] if again else []))
        if not code:
            commit(f"Lab {it.id}: the handout", f"labs/{it.id}")
        return {"code": code, "text": text, "forge": taken}
    if what == "make":
        make(it)
        return {}
    if what == "forge":
        taken = take_forge(it, False)
        make(it)
        return {"code": 0, "text": "", "forge": taken}
    if what == "unlock":
        code, text = lab("unlock", it.id)
        folder = workspace.lab_folder(it) / "solution"
        return {"code": code, "text": text, "files": sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())[:400] if not code else []}
    before = latest(it)
    code, text = lab(what, it.id)
    if what == "reveal":
        return {"code": code, "text": text, "names": [line.strip() for line in text.split("\n") if line.startswith("  ")]}
    return {"code": code, "text": text, "state": state(it), "before": before}


try:
    answer = main(*sys.argv[1:])
except workspace.WorkspaceError as e:
    answer = {"code": 2, "text": f"error: {e}"}
except SystemExit as e:
    answer = {"code": int(e.code or 0), "text": "labkit does not know this command."}
print(json.dumps(answer, default=str), file=said, flush=True)
