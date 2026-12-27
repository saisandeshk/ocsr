"""One input of a problem as a test of its own, for the time machine. It lies in a folder of its own, with what it needs in one.json."""

import json
import signal
import sys
import types
from pathlib import Path

q = json.loads(Path(__file__).with_name("one.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(Path(q["path"]).parent))


def module(name, text, path):
    m = types.ModuleType(name)
    m.__file__ = path
    sys.modules[name] = m
    exec(compile(text, path, "exec"), m.__dict__)
    return m


runtime = module("cases_runtime", q["runtime"], "cases_runtime.py")
solution = getattr(module("solution", Path(q["path"]).read_text(encoding="utf-8-sig"), q["path"]), q["problem"]["function"]["name"])


def test_one():
    args, _ = runtime._prepare(q["problem"], solution, q["input"])
    signal.alarm(60)
    solution(*[args[p["name"]] for p in q["problem"]["function"]["params"]])
