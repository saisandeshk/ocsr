"""Runs a Python program and counts, for each line of the reader's own files, how often it ran and how long that took. The
program is run as `python file args` would. What it calls in a library counts for the line that called it."""

import json
import os
import runpy
import signal
import sys
import threading
import time

out, top, *args = sys.argv[1:]
module = args.pop(1) if args[0] == "-m" else None
path = args.pop(0)
mine = {}  # file name -> its lines, or None when it is not the reader's
functions = {}  # code -> [times called, its own time, its time with what it calls]
calls = {}  # (code that calls, line, code that is called) -> [times, time]
if not hasattr(sys, "monitoring"):
    sys.exit("Counting lines needs Python 3.12 or later. This is " + sys.version.split()[0] + ".")
now = time.perf_counter_ns
local = threading.local()
M = sys.monitoring
TOOL = M.PROFILER_ID


def lines_of(code):
    name = code.co_filename
    try:
        return mine[name]
    except KeyError:
        real = os.path.realpath(name)
        skip = ("/.venv/", "/venv/", "/site-packages/", "/.ocsr/")
        ok = name[:1] != "<" and real.startswith(top + os.sep) and not any(s in real for s in skip)
        mine[name] = {} if ok else None
        return mine[name]


def stack():
    try:
        return local.stack
    except AttributeError:
        local.stack = []
        return local.stack


def spend(s, t):
    """The time since the last event belongs to the line that is running."""
    if s:
        top_ = s[-1]
        d = t - local.at
        cell = top_[1]
        if cell is not None:
            cell[1] += d
        functions[top_[0]][1] += d


def enter(code, new):
    if lines_of(code) is None:
        return M.DISABLE
    s = stack()
    t = now()
    spend(s, t)
    functions.setdefault(code, [0, 0, 0])[0] += new
    s.append([code, None, 0, now(), new])
    local.at = now()


def start(code, offset):
    return enter(code, 1)


def resume(code, offset):
    """A generator goes on. That is no call of it."""
    return enter(code, 0)


def line(code, number):
    lines = lines_of(code)
    if lines is None:
        return M.DISABLE
    s = stack()
    t = now()
    if not s or s[-1][0] is not code:  # it was running before we came, or is a generator that goes on
        spend(s, t)
        functions.setdefault(code, [0, 0, 0])
        if not s:
            s.append([code, None, 0, t, 1])
    else:
        spend(s, t)
    cell = lines.get(number)
    if cell is None:
        cell = lines[number] = [0, 0]
    cell[0] += 1
    s[-1][1], s[-1][2] = cell, number
    local.at = now()


def end(code, *_):
    if lines_of(code) is None:
        return None
    s = stack()
    t = now()
    spend(s, t)
    if s and s[-1][0] is code:
        _, _, _, began, new = s.pop()
        if not any(f[0] is code for f in s):
            functions[code][2] += t - began
        if s:
            key = (s[-1][0], s[-1][2], code)
            c = calls.get(key)
            if c is None:
                c = calls[key] = [0, 0]
            c[0] += new
            c[1] += t - began
    local.at = now()


def write():
    fns = []
    index = {}
    for code, (n, own, whole) in functions.items():
        index[code] = len(fns)
        fns.append([code.co_qualname, os.path.realpath(code.co_filename), code.co_firstlineno, n, own, whole or own])
    files = {}
    for name, lines in mine.items():
        if lines:
            files[os.path.realpath(name)] = [[k, v[0], v[1]] for k, v in sorted(lines.items())]
    links = [[index[a], index[b], ln, n, t] for (a, ln, b), (n, t) in calls.items()]
    with open(out + ".new", "w") as f:
        json.dump({"files": files, "fns": fns, "calls": links}, f)
    os.replace(out + ".new", out)


top = os.path.realpath(top)
sys.argv = [path, *args]
sys.path[0] = os.getcwd() if module else os.path.dirname(os.path.abspath(path))
M.use_tool_id(TOOL, "ocsr")
E = M.events
M.register_callback(TOOL, E.PY_START, start)
M.register_callback(TOOL, E.PY_RESUME, resume)
M.register_callback(TOOL, E.LINE, line)
for e in (E.PY_RETURN, E.PY_YIELD, E.PY_UNWIND):
    M.register_callback(TOOL, e, end)
# Stop asks a program to end. What was counted until then is worth as much.
signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
M.set_events(TOOL, E.PY_START | E.PY_RESUME | E.LINE | E.PY_RETURN | E.PY_YIELD | E.PY_UNWIND)
try:
    if module:
        runpy.run_module(module, run_name="__main__", alter_sys=True)
    else:
        runpy.run_path(path, run_name="__main__")
except BaseException as e:
    # As if we were not here: what stands above the program's own frames is ours.
    M.set_events(TOOL, 0)
    if isinstance(e, SystemExit):
        raise
    t = e.__traceback__
    while t and lines_of(t.tb_frame.f_code) is None:
        t = t.tb_next
    sys.excepthook(type(e), e.with_traceback(t), t)
    sys.exit(130 if isinstance(e, KeyboardInterrupt) else 1)
finally:
    M.set_events(TOOL, 0)
    for s in [getattr(local, "stack", [])]:
        while s:
            code, _, _, b, _ = s.pop()
            functions[code][2] += now() - b
    write()
