"""How the time of the reader's function grows with its input, beside that of the problem's own solution on the same inputs.

The large inputs of the tests are made anew in sizes that double. What counts is the processor's time, the least of several rounds, since
other programs only ever add to it. Where a test counts how often the list is read, reads are counted instead: those are exact.

One line of JSON comes out: {"points": [[size, yours, theirs]], …}, or none where nothing can be told. growth.ts makes sentences of it.
"""

import gc
import math
import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge import Endless, Judge, Said, begin  # noqa: E402

del sys.path[0]

SIDES = ("rows", "cols")
SIZES = ("n", "nodes", "count", "size")
BUDGET = 2.6
# Shorter than this and the clock measures itself.
LEAST = 0.4


def gens(case):
    return {n: v["$gen"] for n, v in case["input"].items() if isinstance(v, dict) and "$gen" in v}


def big(case):
    """How large a case is: the largest of its inputs, in things."""
    g = gens(case)
    if not g:
        return next(iter(case["input"].values()))
    return max(v["rows"] * v["cols"] if "rows" in v else max(v.get(k, 0) for k in SIZES) for v in g.values())


def dup(v):
    return [list(r) if isinstance(r, list) else r for r in v] if isinstance(v, list) and v and isinstance(v[0], list) else list(v) if isinstance(v, list) else v


class Growth:
    def __init__(self, q):
        self.j, self.began = Judge(q), time.monotonic()
        self.failing = q["failing"]
        self.reads = False

    def left(self, part=1.0):
        return self.began + BUDGET * part - time.monotonic()

    def cases(self):
        """The cases that can be had in any size. Those that took too long come first: for them the question is asked."""
        numbers = len(self.j.params) == 1 and self.j.params[0][1] == "int"
        # Lists that meet, or run in a circle, do so at a place that is right for one size only.
        whole = lambda c: all("$gen" in v for v in c["input"].values() if isinstance(v, dict))
        sized = [c for c in self.j.problem["cases"] if "input" in c and whole(c) and (gens(c) or (numbers and c.get("perf")))]
        counted = [c for c in sized if "maxReads" in c]
        self.reads = bool(counted)
        late = [c for c in counted or sized if c["id"] in self.failing]
        return late[:1] or counted or sized

    def made(self, case, size):
        """The input of a case in another size. Numbers that are as large as the list, such as a window of half its length, go with it."""
        full = big(case)
        by = size / full
        if not gens(case):
            return {n: size for n in case["input"]}
        out = {}
        for n, v in case["input"].items():
            if isinstance(v, dict) and "$gen" in v:
                g = dict(v["$gen"])
                grow = [k for k in (SIDES if "rows" in g else SIZES) if isinstance(g.get(k), int) and g[k] > 8]
                for k in grow:
                    g[k] = max(2, round(g[k] * (math.sqrt(by) if grow == [*SIDES] else by)))
                out[n] = self.j.run._gen(g)
            elif isinstance(v, int) and full / 100 <= v <= full:
                out[n] = max(1, round(v * by))
            else:
                out[n] = v
        return out

    def once(self, fn, args, limit, follow=None):
        """Milliseconds, or reads, and the answer. None: it took longer than this, or it broke."""
        j = self.j
        args = {n: dup(v) for n, v in args.items()}
        counter = None
        if self.reads:
            counter = j.run._Reads()
            args = {n: j.run._counted(v, counter) for n, v in args.items()}
        self.late = False
        old, sys.stdout, j.lates = sys.stdout, Said(), 0
        sys.setrecursionlimit(j.depth)
        try:
            a, built = j.run._prepare(j.problem, fn, args)
            a = [a[n] for n, _ in j.params]
            signal.setitimer(signal.ITIMER_VIRTUAL, limit, 0.05)
            sys.settrace(follow)
            t = time.thread_time()
            got = fn(*a)
            ms = (time.thread_time() - t) * 1000
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
            return (counter.count if counter else ms), j.run._finish(j.problem, got, built)
        except Endless:
            self.late = True
        except Exception:
            pass
        finally:
            sys.settrace(None)
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
            sys.stdout = old

    def worst(self, cases):
        """Of several cases the one that takes the reader's function longest at the same size."""
        if len(cases) == 1 or self.reads:
            return max(cases, key=big)
        case = cases[0]
        # Small ones can hide what a large one shows: among few numbers of a wide range none comes twice.
        for size in sorted({min(s, max(map(big, cases))) for s in (2000, 16000, 128000)}):
            took = [r[0] if (r := self.once(self.fn, self.made(c, size), 0.1)) else 1e9 * self.late for c in cases]
            case = cases[took.index(max(took))]
            if max(took) > 12:
                break
        return case

    def measure(self):
        j = self.j
        cases = self.cases()
        if not cases:
            return {}
        self.fn = j.fresh()
        case = self.worst(cases)
        full = max(map(big, cases))
        made = gens(case)
        cells = any("rows" in g for g in made.values())
        times, inputs, by = {}, {}, "double"

        def one(size, part):
            """Both of them once. False: there is no use in a larger one."""
            try:
                args = self.made(case, size)
                j.run._prepare(j.problem, self.fn, {n: dup(v) for n, v in args.items()})
            except Exception:  # there is none of this size: two lists may have to meet at a place that it does not reach
                return True
            theirs = self.once(j.solution, args, 0.35)
            if not theirs:
                return False
            mine = self.once(self.fn, args, 0.35)
            if not mine:
                self.cut = size if self.late else None
                return False
            if not j.same(mine[1], theirs[1]):
                return self.left(part) > 0  # so small an input can break what the problem promises
            inputs[size], times[size] = args, [mine[0], theirs[0]]
            return (self.reads or max(times[size]) <= 90) and self.left(part) > 0

        def long():
            return [s for s in times if self.reads or max(times[s]) >= LEAST]

        self.cut = None
        size = max(8, full >> 14 if made else min(1000, full >> 14))
        while size <= 2 * full and one(size, 0.55):
            size *= 2
        if not self.reads and not cells and len(long()) < 3 and (self.cut or times and (full <= 64 or max(max(times.values())) > 20)):
            # Twice the input is too much for it. Then one thing more at a time.
            size = max([s for s in times if max(times[s]) < LEAST], default=2)
            if size < 64:
                was, times, inputs, by, cut, self.cut = times, {}, {}, "one", self.cut, None
                while size <= 2 * full and one(size, 0.6):
                    size += 1
                few = long()
                # Among a few more of a hundred, twice as many combinations are not to be seen.
                if len(few) < 3 or (max(times[few[-1]]) / max(times[few[0]])) ** (1 / (len(few) - 1)) < 1.35:
                    times, by, self.cut, inputs = was, "double", cut, {}
        sizes = long()[-6:]
        if not self.reads:
            # Other programs, and what is loaded for the first time, only add to it.
            while self.left(0.75) > 0 and sizes and all(s in inputs for s in sizes):
                for s in sizes:
                    for i, fn in enumerate((self.fn, j.solution)):
                        if r := self.once(fn, inputs[s], 1):
                            times[s][i] = min(times[s][i], r[0])
        grown = [k for g in made.values() for k in SIZES if isinstance(g.get(k), int) and g[k] > 8]
        out = {
            "of": "reads" if self.reads else "ms",
            "by": by,
            "points": [[s, *times[s]] for s in sizes],
            "cut": self.cut,
            "what": "cells" if cells else "input" if made else "n",
            # Whether it is one size that grows. With two, n * m looks like n * n.
            "single": not made or len(grown) == 1,
            "numbers": any("hi" in g for g in made.values()),
        }
        return out | (self.where(inputs, times, by) if not self.reads else {})

    def where(self, inputs, times, by):
        """The line that takes the time: how often it runs at one size and at the next, and how long it takes each time."""
        pairs = [(a, b) for a, b in zip(times, [*times][1:]) if a in inputs and b in inputs]
        fit = [p for p in pairs if times[p[1]][0] <= 12] or pairs[:1]
        if not fit:
            return {}
        a, b = (self.followed(inputs[s]) for s in fit[-1])
        if not a or not b:
            return {}
        out = {}
        calls = [{k[1]: v[0] for k, v in x.items() if isinstance(k, tuple)} for x in (a, b)]
        if calls[1] and (most := max(calls[1], key=calls[1].get)) in calls[0]:
            out["calls"] = {"name": most, "sizes": fit[-1], "runs": [c[most] for c in calls]}
        a, b = ({k: v for k, v in x.items() if isinstance(k, int)} for x in (a, b))
        if not b:
            return out
        line = max(b, key=lambda k: b[k][1])
        share = b[line][1] / sum(t for _, t in b.values())
        if line not in a or share < 0.4:
            return out
        with open(self.j.path, encoding="utf-8-sig") as f:
            text = f.read().split("\n")[line - 1].strip()
        return out | {"line": {"no": line, "text": text[:120], "sizes": fit[-1], "runs": [a[line][0], b[line][0]], "each": [a[line][1] / a[line][0], b[line][1] / b[line][0]]}}

    def followed(self, args):
        """{line: [how often, seconds], ("call", name): [how often]} of the reader's own file."""
        count, last, clock, path = {}, [None, 0.0], time.perf_counter, self.j.path

        def into(frame, event, _):
            code = frame.f_code
            if code.co_filename != path:
                return None
            if code.co_name[0] != "<":
                count.setdefault(("call", code.co_name), [0])[0] += 1
            return on

        def on(frame, event, _):
            now = clock()
            if last[0] is not None:
                count[last[0]][1] += now - last[1]
            last[0] = frame.f_lineno if event == "line" else None
            if event == "line":
                count.setdefault(frame.f_lineno, [0, 0.0])[0] += 1
            last[1] = clock()
            return on

        return self.once(self.j.fresh(), args, 0.8, into) and count


def main():
    q, answer = begin()
    signal.signal(signal.SIGALRM, lambda *_: os._exit(0))
    signal.setitimer(signal.ITIMER_REAL, BUDGET * 3)
    g = Growth(q)
    g.j.stuck = lambda: os._exit(0)
    gc.disable()
    try:
        answer(g.measure())
    except MemoryError:
        pass
    os._exit(0)


main()
