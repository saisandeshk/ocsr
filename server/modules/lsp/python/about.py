"""What a name of a library says about itself. Run by the Python that runs the reader's programs (about.ts): a line of JSON for each question.

    {"id": 1, "file": "…/torch/nn/modules/linear.py", "line": 52}      what is made at this line, counted from 0
    {"id": 2, "module": "numpy", "name": "array"}                      what a module calls this

The answer: {"id", "name", "kind", "doc", "call"}. The text is taken from the source where it stands there. Many have theirs only when they
run: what is written in C, and what a decorator makes. Then the package is loaded, as the reader's program would load it."""

import ast
import importlib
import inspect
import json
import os
import re
import sys
import warnings
from functools import lru_cache

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", TF_CPP_MIN_LOG_LEVEL="3", TOKENIZERS_PARALLELISM="false")
warnings.simplefilter("ignore")
# What a package prints while it is loaded is no answer.
answers = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
quiet = os.open(os.devnull, os.O_RDWR)
os.dup2(quiet, 1)
os.dup2(quiet, 2)

del sys.path[0]  # the folder of this file, whose names are nobody's packages
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@lru_cache(maxsize=24)
def parsed(path, _changed):
    with open(path, "rb") as f:
        return ast.parse(f.read())


def tree(path):
    return parsed(path, os.stat(path).st_mtime_ns)


def inside(node):
    for part in ("body", "orelse", "finalbody"):
        yield from getattr(node, part, None) or []
    for h in getattr(node, "handlers", None) or []:
        yield from h.body


def made_at(node, line, above=()):
    """The names that lead to what is made at a line, and the statement itself."""
    for s in inside(node):
        if isinstance(s, DEFS):
            if s.lineno == line:
                return (*above, s.name), s
            if s.lineno < line <= s.end_lineno:
                return made_at(s, line, (*above, s.name))
        elif isinstance(s, (ast.Assign, ast.AnnAssign)) and s.lineno <= line <= s.end_lineno:
            for t in s.targets if isinstance(s, ast.Assign) else [s.target]:
                if isinstance(t, ast.Name):
                    return (*above, t.id), s
        elif getattr(s, "lineno", line + 1) <= line <= getattr(s, "end_lineno", -1):
            return made_at(s, line, above)
    return None, None


def module_of(path):
    """The name under which a file is imported."""
    path = os.path.realpath(path)
    best = ""
    for p in sys.path:
        p = os.path.realpath(p or ".")
        if path.startswith(p + os.sep) and len(p) > len(best):
            best = p
    if not best:
        return ""
    name = re.sub(r"(/__init__)?\.pyi?$", "", path[len(best) + 1 :])
    return name.replace(os.sep, ".")


def running(module, names):
    """The thing itself, as a running program has it."""
    parts = module.split(".")
    for n in range(len(parts), 0, -1):
        try:
            x = importlib.import_module(".".join(parts[:n]))
        except BaseException:
            continue
        for p in (*parts[n:], *names):
            # A class says itself what it has; asked for an attribute, it may begin to work.
            x = inspect.getattr_static(x, p) if isinstance(x, type) else getattr(x, p)
        return x
    raise LookupError(module)


def call(name, x, doc):
    """How it is called, as one would write it down."""
    first = doc.lstrip().split("\n\n")[0].replace("\n", " ") if doc else ""
    m = re.match(r"(?:[\w.]+\.)?(\w+)\((.*?)\)(?:\s*->\s*(.+))?$", re.sub(r"\s+", " ", first)[:600])
    if m and m[1] == name:
        return f"{name}({m[2]})" + (f" -> {m[3]}" if m[3] and len(m[3]) < 60 else "")
    try:
        s = inspect.signature(x)
        s = s.replace(parameters=[p.replace(annotation=p.empty) for p in s.parameters.values()], return_annotation=s.empty)
        s = re.sub(r"<([\w. ]+?)(?: object)? at 0x\w+>|<class '([\w.]+)'>|<(no value)>", lambda m: (m[1] or m[2] or "…").split(".")[-1], str(s))
        return name + s
    except (ValueError, TypeError):
        return ""


def kind(x):
    return "class" if isinstance(x, type) else "module" if inspect.ismodule(x) else "function" if callable(x) else "value"


def about(q):
    static, name, module, names = "", "", "", ()
    if "file" in q:
        t = tree(q["file"])
        names, s = made_at(t, q["line"] + 1)
        if not names:
            if q["line"] > 0 or q["file"].rsplit("/", 1)[-1] in ("",):
                return {}
            names, s = (), t  # the module itself
        if isinstance(s, (*DEFS, ast.Module)):
            static = ast.get_docstring(s) or ""
        module = module_of(q["file"])
        # A class that says nothing may say it where it is made.
        if not static and isinstance(s, ast.ClassDef):
            init = next((x for x in s.body if isinstance(x, DEFS) and x.name == "__init__"), None)
            static = (init and ast.get_docstring(init)) or ""
        name = names[-1] if names else module.rsplit(".", 1)[-1]
        if static and not q.get("call"):
            what = "class" if isinstance(s, ast.ClassDef) else "module" if isinstance(s, ast.Module) else "function"
            return {"name": ".".join((module, *names)), "kind": what, "doc": static}
        if not module:
            return {"name": name, "kind": "", "doc": static}
    else:
        module, names = q["module"], tuple(q["name"].split(".")) if q.get("name") else ()
        name = names[-1] if names else module.rsplit(".", 1)[-1]
    x = running(module, names)
    if isinstance(x, (staticmethod, classmethod)):
        x = x.__func__
    doc = inspect.getdoc(x) or ""
    # A plain value has the text of its type, which says nothing about it.
    if kind(x) == "value" and not isinstance(x, property) and doc == inspect.getdoc(type(x)):
        doc = ""
    return {"name": ".".join((module, *names)), "kind": kind(x), "doc": static or doc, "call": call(name, x, doc) if callable(x) else ""}


for line in sys.stdin:
    try:
        q = json.loads(line)
    except ValueError:
        continue
    try:
        a = about(q)
    except BaseException as e:
        a = {"error": f"{type(e).__name__}: {e}"[:300]}
    print(json.dumps({"id": q.get("id"), **a}), file=answers, flush=True)
