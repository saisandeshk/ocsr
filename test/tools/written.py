"""Where a Python program makes a name, uses one of its own, and first uses one that it imports. For imports.ts.

    written.py EACH FILE…    one line of JSON for each file, with at most EACH places of every kind

A place is what stands before it, as somebody has it on the screen who writes the program from the top down; the name that is typed there;
and the brackets that the editor has closed already."""

import ast
import importlib.util
import json
import sys
import warnings
from functools import cache

CLOSE = {"(": ")", "[": "]", "{": "}"}


@cache
def here(top):
    """Whether this Python has a package."""
    return top in sys.builtin_module_names or importlib.util.find_spec(top) is not None


def open_brackets(text):
    """The brackets that are open at the end of a text, strings and comments left out."""
    deep, i = [], 0
    while i < len(text):
        c = text[i]
        if c == "#":
            i = text.find("\n", i)
            if i < 0:
                break
        elif c in "\"'":
            q = c * 3 if text.startswith(c * 3, i) else c
            i += len(q)
            while i < len(text) and not text.startswith(q, i):
                i += 2 if text[i] == "\\" else 1
            i += len(q) - 1
        elif c in CLOSE:
            deep.append(CLOSE[c])
        elif c in ")]}" and deep:
            deep.pop()
        i += 1
    return "".join(reversed(deep))


def places(source):
    """(kind, line, column, name) of every name in a program, by what happens to it there."""
    tree = ast.parse(source)
    lines = source.split("\n")
    made, out, brought = set(), [], {}

    def find(name, line, column=0):
        at = lines[line - 1].find(name, column)
        return None if at < 0 else (line, at)

    def new(how, name, where):
        made.add(name)
        if where:
            out.append(("new", how, *where, name))

    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            new("def", n.name, find(n.name, n.lineno, n.col_offset + 4))
        elif isinstance(n, ast.arg):
            new("parameter", n.arg, (n.lineno, n.col_offset))
        elif isinstance(n, ast.ExceptHandler) and n.name:
            new("as", n.name, find(" as " + n.name, n.lineno) and (n.lineno, find(" as " + n.name, n.lineno)[1] + 4))
        elif isinstance(n, ast.keyword) and n.arg:
            out.append(("new", "keyword", n.lineno, n.col_offset, n.arg))
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                name = a.asname or a.name.split(".")[0]
                if a.name != "*" and n.col_offset == 0:
                    brought[name] = (n, a)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            new("target", n.id, (n.lineno, n.col_offset))
    first = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            if n.id in made and n.id not in brought:
                out.append(("use", "own", n.lineno, n.col_offset, n.id))
            elif n.id in brought and n.id not in made:
                first[n.id] = min(first.get(n.id, (1e9, 0)), (n.lineno, n.col_offset))
    for name, (line, column) in first.items():
        n, a = brought[name]
        if n.lineno >= line or isinstance(n, ast.ImportFrom) and (n.level or n.module == "__future__"):
            continue
        if not here((n.module if isinstance(n, ast.ImportFrom) else a.name).split(".")[0]):
            continue
        says = f"import {a.name}" if isinstance(n, ast.Import) else f"from {n.module} import {a.name}"
        out.append(("wanted", says + (f" as {a.asname}" if a.asname else ""), line, column, name))
    return out, brought


def without(lines, n, a):
    """The lines of a program in which one name is not imported."""
    rest = [x for x in n.names if x is not a]
    now = list(lines)
    now[n.lineno - 1 : n.end_lineno] = [""] * (n.end_lineno - n.lineno + 1)
    if rest:
        names = ", ".join(x.name + (f" as {x.asname}" if x.asname else "") for x in rest)
        now[n.lineno - 1] = f"import {names}" if isinstance(n, ast.Import) else f"from {n.module} import {names}"
    return now


def main(each, *files):
    for path in files:
        with open(path, encoding="utf-8") as f:
            source = f.read()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                found, brought = places(source)
        except (SyntaxError, ValueError):
            continue
        lines = source.split("\n")
        by, out = {}, []
        for kind, how, line, column, name in sorted(found, key=lambda x: (x[2], x[3])):
            # Columns count bytes here, and a place with other letters before it is left out. So are names nobody types out.
            before = lines[line - 1][:column]
            if not before.isascii() or name.startswith("_") or len(name) < 2 or not lines[line - 1].startswith(name, column):
                continue
            by.setdefault((kind, how if kind == "new" else ""), {}).setdefault(name, (how, line, before))
        for (kind, _), names in by.items():
            all = list(names.items())
            step = max(1, len(all) / each)
            for name, (how, line, before) in (all if kind == "wanted" else [all[int(i * step)] for i in range(min(each, len(all)))]):
                text = without(lines, *brought[name]) if kind == "wanted" else lines
                head = "\n".join([*text[: line - 1], before])
                out.append({"kind": kind, "how": how, "name": name, "before": head, "after": open_brackets(head)})
        print(json.dumps({"path": path, "places": out}))


main(int(sys.argv[1]), *sys.argv[2:])
