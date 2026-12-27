"""The reader's own cases of a problem. Each is only an input, typed as the arguments of a call: what is right comes from the solution.

One line of JSON for each comes out, as smallest.py says what it has found. {"how": "none"} is one that cannot be judged, and why.
"""

import ast
import os
import signal
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge import Judge, Went, begin  # noqa: E402
from telling import told  # noqa: E402

del sys.path[0]

NAMES = {"int": "a whole number", "str": "a string", "list[int]": "a list of whole numbers", "list[str]": "a list of strings", "list[list[int]]": "a list of lists of whole numbers"}
NAMES |= {"TreeNode": "a tree, written level by level as `[2, 1, 3, None, 4]`", "ListNode": "a linked list, written as `[1, 2, 3]`", "list[ListNode]": "a list of linked lists, each written as `[1, 2, 3]`"}


class Unread(Exception):
    """Why an input cannot be used, for the reader."""


def fits(kind, v):
    if kind == "ListNode" and isinstance(v, dict):
        return fits("list[int]", v.get("values")) and all(k in ("values", "cycle", "join") for k in v)
    if kind in ("ListNode", "TreeNode"):
        return isinstance(v, list) and all(fits("int", x) or (x is None and kind == "TreeNode") for x in v)
    if kind.startswith("list["):
        return isinstance(v, list) and all(fits(kind[5:-1], x) for x in v)
    return {"int": isinstance(v, int) and not isinstance(v, bool), "str": isinstance(v, str)}.get(kind, True)


def plain(v):
    """Tuples are typed as easily as lists."""
    return [plain(x) for x in v] if isinstance(v, (list, tuple)) else v


def typed(j, text):
    names = [n for n, _ in j.params]
    text = text.strip().removeprefix(j.name).strip() if text.strip().startswith(j.name) else f"({text}\n)"
    try:
        call = ast.parse("f" + text, mode="eval").body
        some = [plain(ast.literal_eval(a)) for a in call.args]
        more = {k.arg: plain(ast.literal_eval(k.value)) for k in call.keywords}
    except (SyntaxError, ValueError, TypeError, AttributeError, MemoryError, RecursionError):
        raise Unread("This cannot be read as the arguments of a call. They are written as in Python, with a comma between them.") from None
    if len(some) + len(more) != len(names) or set(more) != set(names[len(some) :]):
        raise Unread(f"It takes {'one argument' if len(names) == 1 else f'{len(names)} arguments'}: {', '.join(f'`{n}`' for n in names)}.")
    args = dict(zip(names, some)) | more
    for n, kind in j.params:
        if not fits(kind, args[n]):
            raise Unread(f"`{n}` is {NAMES.get(kind, kind)}.")
    return args


def right(j, args):
    want = j.said(j.solution, args, 2.0)
    if not want:
        raise Unread("The problem does not say what is right for this input: its own solution cannot take it.")
    slow = j.brute and j.said(j.brute, args, 0.5)
    if slow and not j.same(slow[0], want[0]):
        raise Unread("The problem does not say what is right for this input: its two solutions give different answers. Look at what it promises about its input.")
    return want[0]


def main():
    q, answer = begin()
    j = Judge(q)
    now = None

    def stuck():
        answer(told(j, *now, Went("endless", still=False, state={})))
        os._exit(0)

    j.stuck = stuck
    signal.signal(signal.SIGALRM, lambda *_: os._exit(0))
    signal.setitimer(signal.ITIMER_REAL, 8)
    for text in q["cases"]:
        try:
            args = typed(j, text)
            now = args, right(j, args)
        except Unread as e:
            answer({"how": "none", "message": str(e)})
            continue
        w = j.call(*now, j.limit)
        answer({**told(j, *now, w), "ms": w.ms})
    os._exit(0)


main()
