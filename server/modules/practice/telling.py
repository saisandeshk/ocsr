"""How a call and what came of it are put into words, for one who has to find the mistake in it."""

import ast
import json
import re
from collections import Counter

from judge import python
from rules import broken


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


def told(j, args, want, w):
    out = {"how": w.how, "want": want, "call": called(j, args), "wanted": python(want), "line": w.line, "printed": w.out[:600] or None, **given(j, args)}
    if w.how == "wrong":
        try:
            out["got"] = json.loads(json.dumps(w.got))
        except (TypeError, ValueError):
            pass
        out["gave"] = python(w.got)
    elif size(args)[0] > 100:
        del out["wanted"]  # a page of numbers, and none of them matters
    if w.how == "endless":
        out["error"], out["message"] = "No end", f"it was stopped after {'half a second' if j.limit == 0.5 else f'{j.limit:.1f} seconds'}."
    elif w.how == "error":
        # What the runtime says about an answer that it cannot read is no error of the reader's code.
        out["error"], out["message"] = None if w.error == "AssertionError" and not w.line else w.error, w.message
    out["why"] = why(j, args, want, w)
    return out


def given(j, args):
    """The input itself, and as one would type it. What fills a page is not worth typing."""
    text = ", ".join(repr(args[n]) for n, _ in j.params)
    return {"input": args, "text": text} if len(text) < 8000 else {}


def called(j, args):
    """The call as one would type it. Linked lists and trees stand below it, written as the page of the problem writes them."""
    inline, below = [], []
    for n, kind in j.params:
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
    return "\n".join([f"{j.name}({', '.join(inline)})", *below])


def chain(v):
    """3 -> 2 -> 0, as on the pages."""
    return " -> ".join(map(str, v)) if len(v) <= 40 else f"{' -> '.join(map(str, v[:12]))} -> … {len(v):,} nodes"


def brief(v):
    s = repr(v)
    if len(s) <= 400:
        return s
    kind = "numbers" if isinstance(v, list) and all(isinstance(x, (int, type(None))) for x in v) else "letters" if isinstance(v, str) else "entries"
    return f"{s[:60]} … {len(v):,} {kind}"


NAMES = {"int": "a number", "float": "a float", "str": "a string", "list": "a list", "bool": "True or False", "set": "a set", "dict": "a dict"}


def why(j, args, want, w):
    """What can be said about a wrong answer from the two answers alone. Only what is surely so."""
    said, got = [], w.got
    if w.error == "RecursionError":
        return ["It calls itself about a thousand times deep, and there Python stops it." if size(args)[0] > 300 else "It calls itself again and again, and no call comes to an end."]
    if w.how == "endless":
        state = ", ".join(f"{k} = {v}" for k, v in list(w.state.items())[:6])
        grows = " and ".join(f"`{k}`" for k in w.grows)
        end = " Nothing in it changes any more." if w.still else f" {grows} keeps growing." if len(w.grows) == 1 else f" {grows} keep growing." if grows else ""
        return [f"It was in line {w.line} then" + (f", with `{state}`." if state else ".") + end] if w.line else []
    if len(args) < 3 and (empty := [f"`{n}`" for n, v in args.items() if v in ([], "")]):
        said.append(f"{' and '.join(empty)} can be empty.")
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
            if a == "generator":
                return [*said, f"There is a `yield` in it, so it returns a generator. What is asked for is {NAMES.get(b, b)}."]
            return [*said, f"It returns {NAMES.get(a, 'something of the type ' + a)}. What is asked for is {NAMES.get(b, b)}."]
    if w.shared:
        with open(j.path, encoding="utf-8-sig") as f:
            rows = re.search(r"\]\s*\*", f.read())
        said.append(
            "Its rows are one and the same list. `[[0] * n] * m` makes one row and points to it m times."
            if rows
            else "It holds one and the same list several times, and each shows what that list held last. Put a copy of it in."
        )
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
    if not got:
        return []  # one sees that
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
