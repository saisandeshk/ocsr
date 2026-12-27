"""The smallest input on which the reader's function is wrong, crashes or never ends, for a problem with cases.

It goes from tiny inputs upwards. The first that fails is made smaller step by step for as long as it still fails. Which inputs a problem
means is written down nowhere, so it is read off: what all inputs of the problem itself have in common (sorted, all different, k no larger
than the list, a tree that is a search tree) has to hold for a smaller one as well, and both solutions have to agree on it.

One line of JSON comes out. {"found": …} or {"none": how many were tried}.
"""

import ast
import itertools
import json
import os
import signal
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge import Judge, Went, ask, python  # noqa: E402
from rules import broken  # noqa: E402

del sys.path[0]

EDGES = ("edges", "connections", "roads", "flights", "prerequisites")
# What these are made of cannot be taken apart: a smaller one is only ever made anew.
WHOLE = {"roman", "path_string", "nested_encoding", "arith_expr", "calc_expr", "rpn", "alien_words", "sentence", "straights", "digit_array", "choice"}
# Of these a line can be left out, but nothing in it can be changed.
LINES = {"stack_ops", "word_ops", "design_ops", "equation_list"}
SIZES = ("n", "rows", "cols", "count", "nodes", "size", "extra")


# ── trees as (value, left, right) ──
def grown(level):
    if not level or level[0] is None:
        return None
    root = [level[0], None, None]
    row, i = [root], 1
    for node in row:
        for side in (1, 2):
            if i < len(level):
                if level[i] is not None:
                    node[side] = [level[i], None, None]
                    row.append(node[side])
                i += 1
    return root


def level(root):
    if not root:
        return []
    out, row = [], [root]
    for node in row:
        out.append(node and node[0])
        if node:
            row += node[1:]
    while out[-1] is None:
        out.pop()
    return out


def inorder(t):
    return inorder(t[1]) + [t[0]] + inorder(t[2]) if t else []


def pruned(t):
    """Every tree that is this one without a node: a child stands in its place, or nothing."""
    if not t:
        return
    yield t[1]
    if t[2]:
        yield t[2]
    for side in (1, 2):
        for s in pruned(t[side]):
            c = list(t)
            c[side] = s
            yield c


# ── what holds for an input ──
def up(x):
    return all(a <= b for a, b in zip(x, x[1:]))


def numbers(x):
    n, c = len(x), Counter(x)
    once = sum(k == 1 for k in c.values())
    top = x.index(max(x)) if x else 0
    return {
        "odd": n % 2 == 1,
        "sorted": up(x),
        "falling": up(x[::-1]),
        "different": len(c) == n,
        "0 to n": sorted(x) == list(range(n)),
        "1 to n": sorted(x) == list(range(1, n + 1)),
        "below n": all(v < n for v in x),
        "up to n": all(v <= n for v in x),
        "one alone": once == 1,
        "two alone": once == 2,
        "others twice": all(k in (1, 2) for k in c.values()),
        "others three times": all(k in (1, 3) for k in c.values()),
        "one again": n - len(c) == 1,
        "one value again": sum(k > 1 for k in c.values()) == 1,
        "mountain": all(a < b for a, b in zip(x[:top], x[1 : top + 1])) and all(a > b for a, b in zip(x[top:], x[top + 1 :])),
        "turned": sum(a > b for a, b in zip(x, x[1:] + x[:1])) <= 1,
        "no 0": 0 not in x,
    }


def letters(s):
    deep = list(itertools.accumulate({"(": 1, ")": -1}.get(c, 0) for c in s))
    return {
        "closed": not deep or (min(deep) >= 0 and deep[-1] == 0),
        "no leading 0": len(s) < 2 or s[0] != "0",
        "single blanks": s == " ".join(s.split()),
        "stars follow": not any(b == "*" and (i == 0 or s[i - 1] == "*") for i, b in enumerate(s)),
    }


def rows(x):
    flat, wide = [v for r in x for v in r], {len(r) for r in x}
    pairs = wide <= {2, 3} and all(isinstance(v, int) for v in flat)
    return {
        "one width": len(wide) < 2,
        "square": all(len(r) == len(x) for r in x),
        "stairs": all(len(r) == i + 1 for i, r in enumerate(x)),
        "none empty": 0 not in wide,
        "rows sorted": all(up(r) for r in x),
        "columns sorted": len(wide) < 2 and all(up(c) for c in zip(*x)),
        "all sorted": up(flat),
        "all different": len(set(flat)) == len(flat),
        "cells 0 to n": sorted(flat, key=str) == sorted(range(len(flat)), key=str),
        "ends after start": pairs and all(r[0] < r[1] for r in x),
        "no loop": pairs and all(r[0] != r[1] for r in x),
        "rows different": len({tuple(r) for r in x}) == len(x),
        "edges different": pairs and len({frozenset(r[:2]) for r in x}) == len(x),
        "by start": up([r[0] for r in x if r]),
        "diagonal 0": all(i < len(r) and r[i] == 0 for i, r in enumerate(x)),
    }


def graph(edges, n, first):
    root = list(range(n + first))

    def find(k):
        while root[k] != k:
            k = root[k]
        return k

    if any(not first <= v < n + first for e in edges for v in e[:2]):
        return {}
    ring = False
    for a, b, *_ in edges:
        a, b = find(a), find(b)
        ring |= a == b
        root[a] = b
    return {"connected": len({find(k) for k in range(first, n + first)}) <= 1, "no ring": not ring, "one edge more": len(edges) == n}


def shape(kind, v):
    """What a value is, whatever its type is called: num, text, nums, words, rows, tree, looped or other."""
    if kind == "TreeNode":
        return "tree"
    if isinstance(v, bool) or v is None:
        return "other"
    if isinstance(v, int):
        return "num"
    if isinstance(v, str):
        return "text"
    if isinstance(v, dict):
        return "looped"
    if isinstance(v, list):
        inner = {type(x) for x in v}
        if inner <= {int}:
            return "rows" if not v and "list[list" in kind else "words" if not v and "str" in kind else "nums"
        if inner == {str}:
            return "words"
        if inner == {list}:
            return "rows"
    return "other"


class Kind:
    """What the inputs of a problem have in common."""

    def __init__(self, params, seen):
        self.params = params
        self.common, self.least, self.most, self.used = None, {}, {}, {}
        for args in seen:
            f = self.facts(args)
            self.common = f if self.common is None else self.common & f
            for name, v in self.measures(args):
                self.least[name] = min(v, self.least.get(name, v))
                self.most[name] = max(v, self.most.get(name, v))
            for name, some in self.values(args):
                self.used.setdefault(name, set()).update(some)
        # Few values, as the coins of a till: no other than these. Letters are always from those that are used.
        self.used = {k: v for k, v in self.used.items() if k[1] == "letters" or len(v) <= 4}

    def holds(self, args):
        return (
            all(self.least.get(k, v) <= v <= self.most.get(k, v) for k, v in self.measures(args))
            and all(set(v) <= self.used[k] for k, v in self.values(args) if k in self.used)
            and self.common <= self.facts(args)
        )

    def measures(self, args):
        for n, kind in self.params:
            v = args[n]
            s = shape(kind, v)
            if s == "num":
                yield (n, "is"), v
            if s in ("nums", "text", "words", "rows"):
                yield (n, "length"), len(v)
            if s in ("nums", "words", "rows") and v:
                inner = [len(x) for x in v] if s != "nums" else v
                yield (n, "from"), min(inner)
                yield (n, "to"), max(inner)
            if s == "rows":
                for c in range(min((len(r) for r in v), default=0) if v and len({len(r) for r in v}) == 1 and len(v[0]) < 4 else 0):
                    if all(isinstance(r[c], int) for r in v):
                        yield (n, "column", c), min(r[c] for r in v)
                        yield (n, "column", c), max(r[c] for r in v)
            if s == "tree":
                some = [x for x in v if x is not None]
                yield (n, "length"), len(some)
                if some:
                    yield (n, "from"), min(some)
            if s == "looped":
                yield (n, "length"), len(v["values"])

    def values(self, args):
        for n, kind in self.params:
            v = args[n]
            s = shape(kind, v)
            if s == "text":
                yield (n, "letters"), set(v)
            elif s == "words":
                yield (n, "letters"), {c for w in v for c in w}
            elif s == "nums":
                yield (n, "numbers"), set(v)
            elif s == "rows" and v and all(isinstance(x, int) for r in v for x in r):
                yield (n, "numbers"), {x for r in v for x in r}

    def facts(self, args):
        f, by = set(), {}
        for n, kind in self.params:
            v = args[n]
            by[n] = s = shape(kind, v)
            some = (
                numbers(v) if s == "nums"
                else letters(v) if s == "text"
                else {"different": len(set(v)) == len(v), "sorted": up(v), "one width": len({len(w) for w in v}) < 2} if s == "words"
                else rows(v) if s == "rows" and all(isinstance(x, int) for r in v for x in r)
                else {}
            )  # fmt: skip
            f |= {(n, k) for k, holds in some.items() if holds}
            if s == "tree":
                t = inorder(grown(v))
                off = [i for i, (a, b) in enumerate(zip(t, sorted(t))) if a != b]
                f |= {(n, k) for k, holds in {"different": len(set(t)) == len(t), "searched": all(a < b for a, b in zip(t, t[1:])), "two swapped": len(off) == 2}.items() if holds}
            if s == "looped":
                f.add((n, "loops" if v.get("cycle", -1) >= 0 else "ends"))
        nums = [n for n in by if by[n] == "num"]
        long = [n for n in by if by[n] in ("nums", "text", "words", "rows")]
        for a, b in itertools.permutations(nums, 2):
            x, y = args[a], args[b]
            f |= {(a, k, b) for k, holds in {"<=": x <= y, "<": x < y, "!=": x != y}.items() if holds}
        for a, b in itertools.permutations(long, 2):
            x, y = args[a], args[b]
            if len(x) == len(y):
                f.add((a, "as long as", b))
                if by[a] == by[b] == "nums":
                    f |= {(a, k, b) for k, holds in {"each <=": all(p <= q for p, q in zip(x, y)), "each <": all(p < q for p, q in zip(x, y))}.items() if holds}
            if len(x) <= len(y):
                f.add((a, "no longer than", b))
            if by[a] == "text" and by[b] == "words" and all(len(w) == len(x) for w in y):
                f.add((a, "as long as each", b))
            if by[a] == "rows" and x and all(isinstance(v, int) and v < len(y) for r in x for v in r):
                f.add((a, "places in", b))
            elif by[a] == "rows" and not x:
                f.add((a, "places in", b))
        for a in nums:
            k = args[a]
            for b in long:
                x = args[b]
                wide = len(x[0]) if by[b] == "rows" and x else 0
                f |= {
                    (a, w, b)
                    for w, holds in {
                        "<= length": k <= len(x),
                        "< length": k < len(x),
                        ">= length": k >= len(x),
                        "< width": k < wide,
                        "<= cells": k <= len(x) * wide,
                        ">= all": by[b] != "nums" or all(v <= k for v in x),
                        "in": by[b] == "nums" and k in x,
                        "keeps near": by[b] == "nums" and all(abs(i - j) <= k for i, j in enumerate(sorted(range(len(x)), key=x.__getitem__))),
                        "above": by[b] == "rows" and all(isinstance(v, int) and v < k for r in x for v in r[:2]),
                    }.items()
                    if holds
                }
                for c in nums:
                    if c > a and k + args[c] - 1 <= len(x):
                        f.add((a, c, "fit in", b))
            for b in by:
                if by[b] == "tree" and k in args[b]:
                    f.add((a, "in", b))
        for e in EDGES:
            if e in by and by[e] == "rows":
                n = next((args[k] for k in ("n", "num_courses") if k in args), None)
                f |= {(e, k) for k, holds in graph(args[e], n if n is not None else max((max(r[:2]) for r in args[e]), default=0), 0 if n is not None else 1).items() if holds}
        return f


# ── making one smaller ──
def size(args):
    """How much there is to read: first how many things, then how large the numbers are."""
    many = large = 0

    def look(v):
        nonlocal many, large
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, int):
            large += abs(v) + (v < 0)
        elif isinstance(v, str):
            many += len(v)
            large += sum(map(ord, v))
        elif isinstance(v, dict):
            look(v["values"])
            many += v.get("cycle", -1) >= 0
        else:
            for x in v:
                many += x is not None
                look(x)

    for v in args.values():
        look(v)
    return many, large


def ranked(v, least):
    """The same order with the smallest numbers there are."""
    flat = sorted({x for r in v for x in (r if isinstance(r, list) else [r])})
    to = {x: i + least for i, x in enumerate(flat)}
    return [[to[x] for x in r] if isinstance(r, list) else to[r] for r in v]


def less(v, least):
    """Numbers nearer to 0 than this one."""
    out = [x for x in (0, 1, v // 2 if v > 0 else -(-v // 2), v - 1 if v > 0 else v + 1) if abs(x) < abs(v) or v < 0 <= x]
    return [x for x in dict.fromkeys(out) if x >= least]


class Search:
    def __init__(self, q):
        self.j = j = Judge(q)
        self.began, self.budget = time.monotonic(), q.get("budget", 2.0)
        self.tried, self.best, self.went, self.earlier = 0, None, None, None
        self.now = None
        j.stuck = self.stuck
        self.spec = (j.problem.get("stress") or {}).get("inputs") or {}
        self.kinds = {n: s["type"] for n, s in self.spec.items()}
        own = [c["input"] for c in j.problem["cases"] if "input" in c and "$gen" not in json.dumps(c["input"])]
        some = [j.run.batch_args(j.problem, {"seed": 7}, i) for i in range(150)] if self.spec else []
        self.kind = Kind(j.params, own + some)
        self.own = sorted((a for a in own if size(a)[0] <= 100), key=size)

    def left(self, part=1.0):
        return self.began + self.budget * part - time.monotonic()

    def fails(self, args, limit=0.12, fn=None):
        """How it went, if it went wrong on an input that the problem means."""
        want = self.j.right(args)
        if want is None:
            return None
        self.tried += 1
        self.now = args
        w = self.j.call(args, want[0], limit, fn)
        return w if w.how != "right" else None

    # Inputs from tiny ones upwards.
    def pool(self):
        nums = [n for n, _ in self.j.params]
        if self.kinds and all(self.spec[n]["type"] == "int" for n in nums):
            low = [self.kind.least.get((n, "is"), 0) for n in nums]
            reach = {1: 400, 2: 20, 3: 8}.get(len(nums), 4)
            some = itertools.product(*[range(lo, lo + reach) for lo in low])
            yield from (dict(zip(nums, t)) for t in sorted(some, key=lambda t: sum(map(abs, t))))
        own = iter(self.own)
        turn = 0
        for cap in range(0, 40):
            for a in itertools.takewhile(lambda a: size(a)[0] <= 2 * cap, own):
                yield a
            if not self.spec:
                continue
            if cap > 12 and turn > 2500:
                break
            made = {n: self.capped(s, cap) for n, s in self.spec.items()}
            for _ in range(12 if cap < 2 else 60):
                turn += 1
                rnd = self.j.run._mulberry32(turn * 7919)
                try:
                    yield {n: self.j.run.sample_input(made[n], rnd) for n in nums}
                except Exception:  # there is none so small
                    pass
        yield from own

    @staticmethod
    def capped(s, cap):
        """The recipe for an input, for at most so many things."""
        s = dict(s)
        if s["type"] == "int" and s["lo"] == s["hi"] > 1:
            s["lo"] = s["hi"] = min(s["hi"], max(1, cap))
        for k in SIZES:
            v = s.get(k)
            if isinstance(v, dict):
                s[k] = {"min": min(v["min"], cap), "max": min(v["max"], cap)}
            elif isinstance(v, int):
                s[k] = min(v, cap)
        if s["type"] == "edge_list":
            s["hi"] = min(s["hi"], max(0, cap - 1))
        return s

    def find(self):
        for args in self.pool():
            if self.left(0.7) < 0:
                break
            if self.kind.holds(args) and (w := self.fails(args)):
                self.best, self.went = args, w
                self.shrink()
                return True
        return self.remembered() or self.large()

    def shrink(self):
        again = True
        while again and self.left(0.95) > 0:
            again = False
            now = size(self.best)
            for args in itertools.chain(self.smaller(self.best), self.around(self.best)):
                if self.left(0.95) < 0:
                    break
                if size(args) < now and self.kind.holds(args) and (w := self.fails(args)):
                    self.best, self.went, again = args, w, True
                    break

    def smaller(self, args):
        """Inputs with something less in them, the boldest first."""
        for a in self.cuts(args):
            yield a
            # With fewer of them, a number that counts them has to be smaller too.
            if not self.kind.holds(a):
                for n, kind in self.j.params:
                    if shape(kind, a[n]) == "num":
                        for v in dict.fromkeys(len(x) + d for x in a.values() if isinstance(x, (list, str)) for d in (0, -1)):
                            if v < a[n]:
                                yield {**a, n: v}
        yield from self.plainer(args)

    def cuts(self, args):
        by = {n: shape(kind, args[n]) for n, kind in self.j.params}
        free = [n for n in by if self.kinds.get(n) not in WHOLE]
        done = set()
        for n in free:
            v = args[n]
            if by[n] == "tree":
                t = grown(v)
                for side in (1, 2):
                    if t and t[side]:
                        yield {**args, n: level(t[side])}
                yield from ({**args, n: level(s)} for s in pruned(t))
            elif by[n] == "looped":
                k = len(v["values"])
                for i in range(k):
                    c = {**v, "values": v["values"][:i] + v["values"][i + 1 :]}
                    if v.get("cycle", -1) >= 0:
                        c["cycle"] = v["cycle"] - (i < v["cycle"])
                    if c.get("cycle", -1) < len(c["values"]):
                        yield {**args, n: c}
            elif by[n] in ("nums", "text", "words", "rows") and n not in done:
                # Lists that belong together lose the same place.
                tied = [m for m in free if m == n or (n, "as long as", m) in self.kind.common]
                done.update(tied)
                long, step = len(v), max(1, len(v) // 2)
                while long:
                    for i in range(0, long, step):
                        c = {**args, **{m: args[m][:i] + args[m][i + step :] for m in tied}}
                        for m in tied:
                            if c[m] and by[m] == "nums" and {(m, "0 to n"), (m, "1 to n")} & self.kind.common:
                                c[m] = ranked(c[m], 0 if (m, "0 to n") in self.kind.common else 1)
                            if c[m] and (m, "cells 0 to n") in self.kind.common:
                                c[m] = ranked(c[m], 0)
                        for m, w in c.items():
                            join = w.get("join") if isinstance(w, dict) else None
                            if join and join["param"] in tied and join["index"] > i:
                                c[m] = {**w, "join": {**join, "index": join["index"] - 1}}
                        yield c
                    if step == 1:
                        break
                    step = max(1, step // 2)
            if by[n] == "rows" and v and (n, "one width") in self.kind.common and n not in EDGES and len(v[0]) > 1:
                for i in range(len(v[0])):
                    c = [r[:i] + r[i + 1 :] for r in v]
                    if (n, "square") in self.kind.common and i < len(c):
                        c = c[:i] + c[i + 1 :]
                    yield {**args, n: ranked(c, 0) if (n, "cells 0 to n") in self.kind.common else c}
            elif by[n] == "rows" and n not in EDGES:
                for i, r in enumerate(v):
                    yield from ({**args, n: v[:i] + [r[:k] + r[k + 1 :]] + v[i + 1 :]} for k in range(len(r)))
            if by[n] == "words" and self.kinds.get(n) not in LINES:
                if v and self.kinds.get(n) == "letter_grid":
                    yield from ({**args, n: [w[:i] + w[i + 1 :] for w in v]} for i in range(len(v[0])))
                else:
                    for i, w in enumerate(v):
                        yield from ({**args, n: v[:i] + [w[:k] + w[k + 1 :]] + v[i + 1 :]} for k in range(len(w)))
            if n in EDGES and by[n] == "rows":
                yield from self.without_node(args, n, by)
        # Words that are all of one length lose the same letter.
        for a, b in itertools.product(free, free):
            if (a, "as long as each", b) in self.kind.common:
                for i in range(len(args[a])):
                    yield {m: x[:i] + x[i + 1 :] if by[m] == "text" else [w[:i] + w[i + 1 :] for w in x] if by[m] == "words" else x for m, x in args.items()}

    def without_node(self, args, edges, by):
        count = next((k for k in ("n", "num_courses") if k in args), None)
        first = 0 if count else 1
        n = args[count] if count else max((max(e[:2]) for e in args[edges]), default=0)
        for v in reversed(range(first, n + first)):
            c = {**args, edges: [[x - (x > v) for x in e[:2]] + e[2:] for e in args[edges] if v not in e[:2]]}
            if count:
                c[count] = n - 1
            for m in by:
                if by[m] == "num" and m != count and (m, "<", count) in self.kind.common and args[m] >= v:
                    if args[m] == v:
                        break
                    c[m] = args[m] - 1
            else:
                yield c

    def plainer(self, args):
        """As many things as before, with smaller numbers and the first letters."""
        by = {n: shape(kind, args[n]) for n, kind in self.j.params}
        nums = [n for n in by if by[n] == "num"]
        for n in nums:
            yield from ({**args, n: v} for v in less(args[n], self.kind.least.get((n, "is"), 0)))
        for n in by:
            v, least = args[n], self.kind.least.get((n, "from"), 0)
            if self.kinds.get(n) in WHOLE | LINES:
                continue
            if by[n] == "tree":
                some = [x for x in v if x is not None]
                to = dict(zip(sorted(set(some)), itertools.count(max(0, least))))
                yield {**args, n: [x if x is None else to[x] for x in v]}
            if by[n] in ("nums", "tree"):
                for low in dict.fromkeys((least, 0, 1)):
                    if by[n] == "nums" and v and low >= least:
                        yield {**args, n: ranked(v, low)}
                for i, x in enumerate(v):
                    if x is None:
                        continue
                    for y in less(x, least):
                        yield {**args, n: v[:i] + [y] + v[i + 1 :]}
                        for m in nums:
                            yield {**args, n: v[:i] + [y] + v[i + 1 :], m: args[m] - (x - y)}
            elif by[n] == "looped":
                yield {**args, n: {**v, "values": ranked(v["values"], 1)}} if v["values"] else args
            elif by[n] == "rows" and all(isinstance(x, int) for r in v for x in r):
                for low in (0, 1):
                    if n not in EDGES:
                        yield {**args, n: ranked(v, low)}
                for i, r in enumerate(v):
                    for k, x in enumerate(r):
                        yield from ({**args, n: v[:i] + [r[:k] + [y] + r[k + 1 :]] + v[i + 1 :]} for y in less(x, self.kind.least.get((n, "column", k), -(10**9))))
            elif by[n] in ("text", "words"):
                used = sorted(self.kind.used.get((n, "letters"), ()))
                every = [c for c in used if c.isalpha()] or used
                here = list(dict.fromkeys("".join(v)))
                if every:
                    plain = [c for c in here if c in every]
                    to = str.maketrans(dict(zip(plain, every)))
                    # A text and what is looked for in it keep the same letters.
                    yield {m: (args[m].translate(to) if by[m] == "text" else [w.translate(to) for w in args[m]] if by[m] == "words" else args[m]) for m in by}
                    if by[n] == "text":
                        yield from ({**args, n: v[:i] + every[0] + v[i + 1 :]} for i in range(len(v)) if v[i] != every[0])
                    else:
                        yield from ({**args, n: v[:i] + [w[:k] + every[0] + w[k + 1 :]] + v[i + 1 :]} for i, w in enumerate(v) for k in range(len(w)) if w[k] != every[0])

    def around(self, args):
        """All that a few small numbers can be. One at a time they may each be as small as they can."""
        by = {n: shape(kind, args[n]) for n, kind in self.j.params}
        slots = [(n, None) for n in by if by[n] == "num"] + [(n, i) for n in by if by[n] == "nums" for i in range(len(args[n]))]
        if not 2 <= len(slots) <= 5 or size(args)[1] <= 4 * len(slots) or any(k in WHOLE for k in self.kinds.values()):
            return
        wide = (12, 11, 6, 4)[len(slots) - 2]
        low = [self.kind.least.get((n, "is" if i is None else "from"), 0) for n, i in slots]
        for t in sorted(itertools.product(*[range(lo, lo + wide) for lo in low]), key=lambda t: sum(map(abs, t))):
            c = {**args, **{n: list(args[n]) for n in by if by[n] == "nums"}}
            for (n, i), v in zip(slots, t):
                if i is None:
                    c[n] = v
                else:
                    c[n][i] = v
            yield c

    # It is right on every input by itself. The tests call it many times, though, and it may remember something.
    def remembered(self):
        fn = self.j.fresh()
        before = []
        for args in itertools.chain(self.own, itertools.islice(self.pool(), 60)):
            if self.left(0.85) < 0:
                return False
            if not self.kind.holds(args):
                continue
            if self.fails(args, fn=fn):
                for first in before:
                    fn = self.j.fresh()
                    self.fails(first, fn=fn)
                    if w := self.fails(args, fn=fn):
                        self.best, self.went, self.earlier = args, w, first
                        return True
                return False
            before.append(args)
        return False

    # Only large inputs go wrong: how large do they have to be?
    def large(self):
        failing = self.j.q.get("failing") or []
        for c in self.j.problem["cases"]:
            if c["id"] not in failing or "input" not in c or "$gen" not in json.dumps(c["input"]):
                continue
            most = max(v["$gen"].get(k, 0) for v in c["input"].values() if isinstance(v, dict) and "$gen" in v for k in SIZES if isinstance(v["$gen"].get(k, 0), int))
            n, good = 32, 0
            while n < 2 * most and self.left() > 0:
                n = min(n, most)
                a, w = self.sized(c, n, most)
                if w and w.how == "error":
                    while n - good > max(1, n // 200) and self.left() > 0:
                        mid = (n + good) // 2
                        b, x = self.sized(c, mid, most)
                        if x and x.how == "error":
                            n, a, w = mid, b, x
                        else:
                            good = mid
                    self.best, self.went = a, w
                    return True
                if n == most or (w and w.how == "endless"):
                    break
                good, n = n, n * 2
        return False

    def sized(self, case, n, most):
        args = {}
        for name, v in case["input"].items():
            if isinstance(v, dict) and "$gen" in v:
                g = dict(v["$gen"])
                for k in SIZES:
                    if isinstance(g.get(k), int) and g[k] > 0:
                        g[k] = max(1, g[k] * n // most)
                v = self.j.run._gen(g)
            args[name] = v
        want = self.j.right(args)
        return args, want and self.j.call(args, want[0], 0.4)

    # ── what is said about it ──
    def stuck(self):
        if self.best is None:
            self.best, self.went = self.now, Went("endless", still=False, state={})
        self.say()

    def say(self):
        out = {"none": self.tried}
        if self.best is not None:
            w = self.went
            if w.how == "endless" and w.state and self.left() > -1:
                # Said only of one that had half a second for what takes the solution no time.
                w = self.j.call(self.best, self.j.right(self.best)[0], 0.5)
            if w.how != "right":
                out = {"found": {"input": self.best, **self.told(self.best, w)}}
        out["ms"] = round((time.monotonic() - self.began) * 1000)
        sys.__stdout__.write(json.dumps(out) + "\n")
        sys.__stdout__.flush()

    def told(self, args, w):
        want = self.j.right(args)[0]
        out = {"how": w.how, "want": want, "call": self.called(args), "wanted": python(want), "line": w.line, "printed": w.out[:600] or None}
        if w.how == "wrong":
            try:
                out["got"] = json.loads(json.dumps(w.got))
            except (TypeError, ValueError):
                pass
            out["gave"] = python(w.got)
        elif w.how == "endless":
            out["message"] = "It was stopped after half a second."
        else:
            # What the runtime says about an answer that it cannot read is no error of the reader's code.
            out["error"], out["message"] = None if w.error == "AssertionError" and not w.line else w.error, w.message
        if self.earlier:
            out["before"] = self.called(self.earlier)
        many = size(args)[0]
        out["large"] = many if many > 100 else None
        out["why"] = [] if self.earlier else why(self.j, args, want, w)
        return out

    def called(self, args):
        """The call as one would type it. Linked lists and trees stand below it, written as the page of the problem writes them."""
        inline, below = [], []
        for n, kind in self.j.params:
            v = args[n]
            if kind in ("ListNode", "TreeNode", "list[ListNode]"):
                inline.append(n)
                if isinstance(v, dict):
                    text = chain(v["values"])
                    if v.get("cycle", -1) >= 0:
                        text += f", and the last points back at position {v['cycle']}"
                    if (v.get("join") or {}).get("index", -1) >= 0:
                        text += f", and the last points at position {v['join']['index']} of {v['join']['param']}" if v["values"] else f"position {v['join']['index']} of {v['join']['param']}"
                    below.append(f"{n} = {text or None}")
                elif kind == "ListNode":
                    below.append(f"{n} = {chain(v) or None}")
                else:
                    below.append(f"{n} = {brief(v)}")
            else:
                inline.append(brief(v))
        return "\n".join([f"{self.j.name}({', '.join(inline)})", *below])


def chain(v):
    """3 -> 2 -> 0, as on the pages."""
    return " -> ".join(map(str, v)) if len(v) <= 40 else f"{' -> '.join(map(str, v[:12]))} -> … {len(v):,} nodes"


def brief(v):
    s = repr(v)
    if len(s) <= 400:
        return s
    kind = "numbers" if isinstance(v, list) and all(isinstance(x, (int, type(None))) for x in v) else "letters" if isinstance(v, str) else "entries"
    return f"{s[:60]} … {len(v):,} {kind}"


def why(j, args, want, w):
    """What can be said about a wrong answer from the two answers alone. Only what is surely so."""
    said, got = [], w.got
    if w.error == "RecursionError":
        return ["It calls itself about a thousand times deep, and there Python stops it." if size(args)[0] > 300 else "It calls itself again and again, and no call comes to an end."]
    if w.how == "endless":
        state = ", ".join(f"{k} = {v}" for k, v in list(w.state.items())[:6])
        end = " Nothing in it changes any more." if w.still else ""
        return [f"It was in line {w.line} then" + (f", with `{state}`." if state else ".") + end] if w.line else []
    if any(v == [] or v == "" for v in args.values()) and len(args) < 3:
        said.append("An empty one is allowed here." if len(args) == 1 else "One of them is empty, which is allowed here.")
    if w.how != "wrong":
        return said
    if got is None and want is not None:
        if w.out.strip() and python(want) in w.out:
            return ["It prints the answer, and returns None. What counts is what it returns."]
        if not returns(j):
            here = next((n for n, kind in j.params if kind == j.problem["function"]["returns"] and kind.startswith("list")), None)
            return ["There is no `return` in it, so what comes back is None." + (f" To change `{here}` is not enough." if here else "")]
        return [*said, "On this way through the function there is no `return`, so what comes back is None."]
    if rule := broken(j.q.get("name"), args, got, want):
        return [rule]
    a, b = type(got).__name__, type(want).__name__
    if a != b and not (a == "tuple" and b == "list"):
        if {a, b} == {"int", "float"}:
            if got == want:
                return [*said, f"The number is right, but {got!r} is {'a float' if a == 'float' else 'an int'} and {want!r} is asked for."]
        elif b != "NoneType":
            names = {"int": "a number", "float": "a float", "str": "a string", "list": "a list", "bool": "True or False", "set": "a set", "dict": "a dict"}
            return [*said, f"It returns {names.get(a, 'something of the type ' + a)}. What is asked for is {names.get(b, b)}."]
    if w.shared:
        said.append("Its rows are one and the same list. `[[0] * n] * m` makes one row and points to it m times.")
    elif j.problem["function"]["returns"] == "TreeNode" and inorder(grown(got)) == inorder(grown(want)):
        said.append("The values are right and in the right order, but the tree has another shape.")
    elif isinstance(got, (list, tuple)) and isinstance(want, list):
        said += lists(list(got), want)
    elif isinstance(got, str) and isinstance(want, str) and sorted(got) == sorted(want):
        said.append("The letters are right, their order is not.")
    for n, v in w.changed.items():
        said.append(f"It changes `{n}` on the way: afterwards it is `{python(v, 120)}`.")
    return said


def returns(j):
    """Whether there is any `return` with something behind it in the function."""
    with open(j.path, encoding="utf-8-sig") as f:
        tree = ast.parse(f.read())
    for d in ast.walk(tree):
        if isinstance(d, ast.FunctionDef) and d.name == j.name:
            return any(isinstance(n, ast.Return) and n.value for n in ast.walk(d))
    return True


def lists(got, want):
    key = lambda v: json.dumps(v)  # noqa: E731
    try:
        a, b = Counter(map(key, got)), Counter(map(key, want))
    except (TypeError, ValueError):
        return []
    if a == b:
        try:
            if want == sorted(want):
                return ["The values are right, but they are not sorted."]
        except TypeError:
            pass
        return ["The values are right, their order is not."]
    if all(isinstance(v, list) for v in got + want):
        inner = [Counter(json.dumps(sorted(v, key=key)) for v in x) for x in (got, want)]
        if inner[0] == inner[1]:
            return ["The lists in it are right, but not the order inside them."]
    more, less = a - b, b - a
    show = lambda c: f"`{python(json.loads(next(iter(c))), 60)}`"  # noqa: E731
    if less and not more:
        n = less.total()
        return [f"{show(less)} is missing." if n == 1 else f"{n} are missing, {show(less)} first."]
    if more and not less:
        n = more.total()
        if all(k in b for k in more):
            return [f"{show(more)} is in it more often than it should be."]
        return [f"{show(more)} does not belong in it." if n == 1 else f"{n} do not belong in it, {show(more)} first."]
    return []


def main():
    out, q = os.dup(1), ask()
    sys.__stdout__ = os.fdopen(out, "w")
    null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(null, fd)
    sys.stdin = open(os.devnull)
    s = Search(q)

    # Whatever the reader's code does, the search is over after this.
    def over(*_):
        s.budget = 0
        s.say()
        os._exit(0)

    signal.signal(signal.SIGALRM, over)
    signal.setitimer(signal.ITIMER_REAL, s.budget + 1.5)
    s.find()
    s.say()
    os._exit(0)


main()
