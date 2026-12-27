"""Calls the reader's function for a problem with cases, one input at a time, and says how it went. Used by smallest.py, own.py
and growth.py.

The question comes as JSON on standard input: the reader's file, and from TrenTorch the problem, its runtime, its solution and the slow
solution that is surely right. Nothing of that is put into the reader's folder.
"""

import collections
import copy
import io
import itertools
import json
import math
import os
import re
import signal
import sys
import time
import types


class Endless(BaseException):
    """No Exception, so that `except Exception` in the reader's code does not keep it going."""


class Said(io.TextIOBase):
    """What is printed, up to a page of it. An endless loop prints without end."""

    def __init__(self):
        self.text = ""

    def writable(self):
        return True

    def write(self, s):
        if len(self.text) < 2000:
            self.text += s
        return len(s)


class Went:
    """How one call went. `how`: right, wrong, error or endless."""

    def __init__(self, how, got=None, **more):
        self.how, self.got, self.error, self.message, self.line, self.out, self.changed, self.shared, self.ms, self.state = how, got, None, None, None, "", {}, False, 0.0, None
        self.still, self.grows = False, []
        self.__dict__.update(more)


def module(name, code, path):
    m = types.ModuleType(name)
    m.__file__ = path
    sys.modules[name] = m
    exec(code, m.__dict__)
    return m


class Judge:
    def __init__(self, q):
        self.q, self.problem = q, q["problem"]
        self.name = self.problem["function"]["name"]
        self.params = [(p["name"], p["type"]) for p in self.problem["function"]["params"]]
        self.run = module("cases_runtime", compile(q["runtime"], "cases_runtime.py", "exec"), "cases_runtime.py")
        self.solution = getattr(module("_solution", compile(q["solution"], "_solution.py", "exec"), "_solution.py"), self.name)
        self.brute = q.get("brute") and getattr(module("_brute", compile(q["brute"], "_brute.py", "exec"), "_brute.py"), self.name)
        self.path = q["path"]
        sys.path[:0] = [os.path.dirname(self.path), *q.get("above", [])]
        # What the tests allow, in seconds. An answer that takes longer is wrong for them too.
        self.limit = max(0.5, q.get("limit", 0) / 1000)
        with open(self.path, encoding="utf-8-sig") as f:
            self.code = compile(f.read(), self.path, "exec")
        self.known, self.looks = {}, None
        # A limit that the reader's code sets for itself holds for one call.
        self.depth = sys.getrecursionlimit()
        signal.signal(signal.SIGVTALRM, self.late)

    def late(self, _, frame):
        # Only while judged code is at work. The timer goes on for a moment after it has been thrown out.
        while frame and frame.f_code.co_filename not in (self.path, "_solution.py", "_brute.py"):
            frame = frame.f_back
        if not frame:
            return
        self.lates += 1
        if self.lates > 30:
            # It catches everything and goes on. There is no other way out of it.
            self.stuck()
            os._exit(0)
        # Its variables, three times: what stays the same will stay so. A round may take a while, so the last look is a later one.
        if self.looks is not None and len(self.looks) < 3:
            if self.lates in (1, 2, self.last):
                some = frame.f_locals.items() if frame.f_code.co_name != "<module>" else ()
                self.looks.append({k: (short(v), len(v) if isinstance(v, SIZED) else 0) for k, v in some if not callable(v)})
            if self.lates < self.last:
                return
        raise Endless

    def stuck(self):
        pass

    def fresh(self):
        """The reader's function as it is when nothing has been called yet: what it keeps between two calls is gone."""
        return getattr(module("solution", self.code, self.path), self.name)

    def prepared(self, fn, args):
        """The arguments themselves, with linked lists and trees made from the reader's own class."""
        made, built = self.run._prepare(self.problem, fn, copy.deepcopy(args))
        return [made[n] for n, _ in self.params], built

    def right(self, args):
        """What is right, or None where the input is not one that the problem means: the solution and the slow one have to agree on it."""
        key = json.dumps(args)
        if key not in self.known:
            self.known[key] = self.settled(args)
        return self.known[key]

    def settled(self, args):
        said = [self.said(fn, args, 0.3) for fn in (self.solution, self.brute) if fn]
        return said[0] if all(said) and all(self.same(s, said[0][0]) for (s,) in said) else None

    def said(self, fn, args, limit):
        """What one of the problem's own solutions gives, or None where it breaks or takes too long."""
        self.lates = 0
        signal.setitimer(signal.ITIMER_VIRTUAL, limit, 0.05)
        try:
            a, built = self.prepared(fn, args)
            return (self.run._canon(self.run._finish(self.problem, fn(*a), built)),)
        except (Exception, Endless):
            return None
        finally:
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)

    def same(self, got, want):
        try:
            if not self.run._same(got, want, self.problem.get("compare", "exact"), self.problem.get("tolerance", 1e-9)):
                return False
            # The random cases compare what is written down: there 2.0 is not 2.
            return self.problem.get("compare", "exact") != "exact" or self.run._digest(got) == self.run._digest(want)
        except (TypeError, ValueError):
            return False

    def call(self, args, want, limit, fn=None):
        """Calls the reader's function once. `limit`: seconds of the processor."""
        old, sys.stdout, self.lates, self.looks = sys.stdout, Said(), 0, []
        self.last = 10 if limit >= self.limit else 3
        sys.setrecursionlimit(self.depth)
        # The clock of the thread: while a timer runs, that of the process only moves with every tick of the kernel.
        t = time.thread_time()
        try:
            signal.setitimer(signal.ITIMER_VIRTUAL, limit, 0.01)
            fn = fn or self.fresh()
            a, built = self.prepared(fn, args)
            t = time.thread_time()
            got = fn(*a)
            ms = (time.thread_time() - t) * 1000
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
            shared = isinstance(got, list) and one_list(got)
            got = self.run._finish(self.problem, got, built)
            changed = {n: x for (n, kind), x in zip(self.params, a) if kind not in ("ListNode", "TreeNode", "list[ListNode]") and x != args[n]}
            w = Went("right" if self.same(got, want) else "wrong", got, changed=changed, shared=shared, ms=ms)
        except Endless as e:
            looks = self.looks if len(self.looks) == 3 else [{}] * 3
            w = Went("endless", line=self.line(e), state={k: v[0] for k, v in looks[2].items()})
            w.still = looks[0] == looks[1] == looks[2] and looks[0] != {}
            w.grows = [k for k, v in looks[2].items() if looks[0].get(k, v)[1] < looks[1].get(k, v)[1] < v[1]]
        except RecursionError as e:
            w = Went("error", error="RecursionError", message=str(e), line=self.line(e, deep=True))
        except BaseException as e:  # sys.exit() in a solution is a mistake like any other
            w = Went("error", error=type(e).__name__, message=str(e)[:400], line=self.line(e))
        finally:
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        w.out, sys.stdout, self.looks = sys.stdout.text, old, None
        return w

    def line(self, e, deep=False):
        """The line of the reader's file where it happened. `deep`: the call that leads into itself again and again."""
        lines, tb = [], e.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == self.path:
                lines.append(tb.tb_lineno)
            tb = tb.tb_next
        return (max(set(lines), key=lines.count) if deep else lines[-1]) if lines else None


SIZED = (str, bytes, bytearray, list, tuple, dict, set, frozenset, collections.deque)


def short(v):
    """A variable in a few letters. It may be very large, and is not written out to find that out."""
    try:
        if isinstance(v, SIZED) and len(v) > 12:
            some = v[:12] if isinstance(v, (str, bytes, bytearray)) else type(v)(itertools.islice(v.items() if isinstance(v, dict) else v, 4))
            return f"{repr(some)[:40]} … {len(v):,} long"
        s = repr(v)
    except Exception:
        return "?"
    return s if len(s) <= 60 else f"{s[:40]} …"


def python(v, most=1500):
    s = re.sub(r" at 0x\w+", "", repr(v))  # where it lies says nothing
    return s if len(s) <= most else s[:most] + " …"


def one_list(rows):
    """Whether a list holds one and the same list more than once. Of empty ones only where there is nothing else."""
    rows = [r for r in rows if isinstance(r, list)]
    full = [id(r) for r in rows if r]
    return len({*full}) < len(full) or len(rows) > 1 and len({*map(id, rows)}) == 1


def sound(v):
    """The same without infinity, for which JSON has no word."""
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)
    return [sound(x) for x in v] if isinstance(v, list) else {k: sound(x) for k, x in v.items()} if isinstance(v, dict) else v


def begin():
    """The question, and a way to answer it. What the reader's code prints or reads is kept away from both."""
    out, q = os.fdopen(os.dup(1), "w"), json.loads(sys.stdin.buffer.read())
    null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(null, fd)
    sys.stdin = open(os.devnull)
    return q, lambda answer: print(json.dumps(sound(answer)), file=out, flush=True)
