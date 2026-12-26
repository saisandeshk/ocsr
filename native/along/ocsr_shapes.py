"""What each line of a program made, while it runs in the desk: the shape of every array and tensor that got a name, what a
function was given and gives back, how many numbers a network learns. And where it stops with an error: the shapes that met.

Each thing is one line of JSON, appended to a file that the desk watches. A line of the program is looked at the first few
times it runs and then left alone, so a long program takes no longer for it. Programs without arrays are not looked at."""
import os
import sys

# How often a statement is looked at, and how often while what stands before it has not been seen finished.
OFTEN, PATIENT = 3, 20_000
# Without sys.monitoring (before Python 3.12) nothing can be left alone line by line, so all of it ends after so many.
EVENTS = 200_000
ARRAYS = ("torch", "numpy", "jax", "jaxlib", "tensorflow", "pandas", "polars", "scipy", "cupy", "mlx", "tinygrad")

# Where it is written: the path of a file, then the opened file, or a list.
out, folder, tool, left = "", "", None, 0
files, scopes, places = {}, {}, {}


# ── What there is to say about a value ─────────────────────────────────────────────────────────────────────────────────
def describe(value, crash=False):
    """(shape, type) as text, or None. The type is left out where it is the usual one."""
    kind = type(value)
    home = (kind.__module__ or "").split(".")[0]
    if hasattr(kind, "named_parameters") and hasattr(kind, "forward"):
        n = sum(p.numel() for p in value.parameters())
        text = repr(value) if crash else ""
        return (text, "") if text and "\n" not in text and len(text) < 90 else (f"{n:,} parameters", "") if n else None
    if home in ARRAYS or hasattr(kind, "shape") or "shape" in getattr(value, "__dict__", ()):
        shape = getattr(value, "shape", None)
        if not isinstance(shape, (tuple, list)):
            return None
        dtype = str(getattr(value, "dtype", "")).replace("torch.", "").replace("<class 'jax.numpy.", "").strip("'>")
        usual = "float32" if home in ("torch", "jax", "jaxlib", "mlx") else "float64"
        place = str(getattr(value, "device", "")) if home == "torch" else ""
        said = [dtype if dtype not in (usual, "object") else "", place if place != "cpu" else ""]
        return str(tuple(shape)).replace("'", ""), " ".join(s for s in said if s)
    return None


def many(value):
    """The same for a few of them in a list, a tuple or a dictionary."""
    if isinstance(value, (list, tuple)) and 0 < len(value) <= 1000:
        all_ = [describe(v) for v in value[:50]]
        if None in all_ or " parameters" in all_[0][0]:
            return None
        if len(set(all_)) == 1:
            return f"{len(value)} × {all_[0][0]}", all_[0][1]
        return ", ".join(a[0] for a in all_[:3]) + (", …" if len(value) > 3 else ""), ""
    if hasattr(value, "items") and hasattr(value, "keys") and 0 < len(value) <= 12:
        all_ = [(k, describe(v)) for k, v in value.items()]
        named = [f"{k} {d[0]}" for k, d in all_ if d and " parameters" not in d[0]]
        return (", ".join(named[:3]) + (", …" if len(named) > 3 else ""), "") if named else None
    return None


def reach(frame, path):
    """What a name like `x` or `self.head.weight` stands for right now. Nothing is called for it."""
    value = frame.f_locals.get(path[0], frame.f_globals.get(path[0]))
    for name in path[1:]:
        if value is None:
            return None
        value = getattr(value, name, None)
    return value


# ── The statements of a file ───────────────────────────────────────────────────────────────────────────────────────────
class Step:
    """One statement, or the head of one that has a body. `next`: what runs right after it when it is done."""

    __slots__ = ("line", "kind", "names", "next", "before", "sizes", "seen", "told", "last")

    def __init__(self, line, kind="set", names=(), next=None, sizes=False):
        self.line, self.kind, self.names, self.next, self.sizes = line, kind, list(names), next, sizes
        self.before, self.seen, self.told, self.last = [], 0, 0, None


class Scope:
    """A function, a class or the file itself: its steps by the line they stand on."""

    __slots__ = ("lines", "given", "calls")

    def __init__(self):
        self.lines, self.given, self.calls = {}, None, 0


def dotted(node):
    import ast

    path = []
    while isinstance(node, ast.Attribute):
        path.insert(0, node.attr)
        node = node.value
    return (node.id, *path) if isinstance(node, ast.Name) else None


def targets(node):
    import ast

    if isinstance(node, (ast.Tuple, ast.List)):
        return [t for x in node.elts for t in targets(x)]
    if isinstance(node, ast.Starred):
        return targets(node.value)
    path = dotted(node)
    return [path] if path and path[0] != "_" else []


class Reader:
    """Reads a file into its scopes, by the line a code object begins on and its name."""

    def __init__(self, tree):
        self.scopes = {}
        self.scope(tree, (0, "<module>"))

    def scope(self, node, key):
        import ast

        s = self.scopes[key] = Scope()
        kept, self.now = getattr(self, "now", None), s
        self.block(node.body, None)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            a = node.args
            every = [*a.posonlyargs, *a.args, *a.kwonlyargs]
            names = [(x.arg,) for i, x in enumerate(every) if not (i == 0 and x.arg in ("self", "cls"))]
            end = max([node.lineno, *(x.end_lineno for x in (*every, *a.defaults, node.returns) if x is not None)])
            s.given = Step(end, "given", names)
        for step in set(s.lines.values()):
            if step.next and step.names:
                step.next.before.append(step)
        self.now = kept

    def block(self, body, after):
        """The first step of a body whose end leads to `after`."""
        for node in reversed(body or []):
            after = self.step(node, after)
        return after

    def put(self, step, first, last):
        # Two statements on one line are seen as one.
        there = self.now.lines.get(last)
        if there and there is not step:
            step.names, step.next = step.names + there.names, there.next
        for line in range(first, last + 1):
            self.now.lines[line] = step
        return step

    def step(self, node, after):
        import ast

        first, last = node.lineno, node.end_lineno
        if isinstance(node, (ast.For, ast.AsyncFor)):
            s = Step(node.iter.end_lineno, names=targets(node.target))
            s.next = self.block(node.body, s)
            self.block(node.orelse, after)
            return self.put(s, first, node.iter.end_lineno)
        if isinstance(node, ast.While):
            s = Step(node.test.end_lineno)
            self.block(node.body, s)
            self.block(node.orelse, after)
            return self.put(s, first, node.test.end_lineno)
        if isinstance(node, ast.If):
            self.block(node.body, after)
            self.block(node.orelse, after)
            return self.put(Step(node.test.end_lineno), first, node.test.end_lineno)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            end = max((i.optional_vars or i.context_expr).end_lineno for i in node.items)
            s = Step(end, names=[t for i in node.items if i.optional_vars for t in targets(i.optional_vars)])
            # At its end Python comes back to the head, to close what was opened.
            s.next = self.block(node.body, s)
            return self.put(s, first, end)
        if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
            final = self.block(node.finalbody, after) if node.finalbody else after
            for h in node.handlers:
                self.block(h.body, final)
                self.put(Step(h.lineno), h.lineno, h.lineno)
            entry = self.block(node.body, self.block(node.orelse, final) if node.orelse else final)
            return self.put(Step(first, next=entry), first, first)
        if type(node).__name__ == "Match":
            for case in node.cases:
                self.block(case.body, after)
            return self.put(Step(first), first, node.subject.end_lineno)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            self.scope(node, (top, node.name))
            return self.put(Step(first, next=after), top, first)
        if isinstance(node, ast.Return):
            return self.put(Step(last, "back"), first, last)
        names, value = [], getattr(node, "value", None)
        if isinstance(node, ast.Assign):
            names = [t for x in node.targets for t in targets(x)]
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and value:
            names = targets(node.target)
        # `B, T, C = x.shape`: there the numbers themselves are what one wants to see.
        sizes = any(isinstance(n, ast.Attribute) and n.attr in ("shape", "size") for n in ast.walk(value)) if names else False
        return self.put(Step(last, names=names, next=after, sizes=sizes), first, last)


def mine(name):
    """The scopes of a file of the workspace that works with arrays, and nothing for every other file."""
    if name in files:
        return files[name]
    files[name] = None
    path, text, cell = name, "", name.startswith("<cell ")
    try:
        if cell:
            import linecache

            # What a cell works with was imported in another.
            text = "".join(linecache.getlines(name)) if any(a in sys.modules for a in ARRAYS) else ""
        else:
            path = os.path.realpath(name)
            if path.startswith(folder + os.sep) and not any(p in path for p in ("site-packages", "/lib/python", "/.venv/")):
                with open(path, "rb") as f:
                    text = f.read(2_000_000).decode(errors="replace")
        if text and (cell or "shape" in text or any(a in text for a in ARRAYS)):
            import ast

            tree = compile(text, name, "exec", ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT, dont_inherit=True)
            files[name] = (path, tree, Reader(tree).scopes)
    except Exception:
        pass
    return files[name]


def scope_of(code):
    if code in scopes:
        return scopes[code]
    found, name = mine(code.co_filename), code.co_name
    s = found[2].get((0 if name == "<module>" else code.co_firstlineno, name)) if found and found[2] else None
    scopes[code] = s
    return s


# ── Telling ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def write(what):
    import json

    global out
    if isinstance(out, list):
        return out.append(what)
    if isinstance(out, str):
        out = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    os.write(out, (json.dumps(what, ensure_ascii=False) + "\n").encode())


def tell(step, code, items):
    step.told += 1
    if items and items != step.last:
        step.last = items
        write({"f": files[code.co_filename][0], "l": step.line, "k": step.kind, "v": items})


def look(step, frame):
    """What the names of a step hold, now that it is done."""
    if step.told > OFTEN:
        return
    items = []
    for path in step.names[:8]:
        value = reach(frame, path)
        said = describe(value) or many(value)
        if not said and step.sizes and type(value) is int:
            said = (str(value), "")
        if said:
            items.append([".".join(path), *said])
    tell(step, frame.f_code, items)


def started(code, _=None, frame=None):
    # The body of a class makes no arrays, nor does a module that is only imported, as a rule. A large project imports hundreds,
    # and none of them is read before one of its functions runs.
    if not code.co_flags & 1 and (code.co_name != "<module>" or (frame or sys._getframe(2)).f_globals.get("__name__") != "__main__"):
        return LEAVE
    s = scope_of(code)
    if s is None:
        return LEAVE
    s.calls += 1
    if s.given and s.given.names:
        look(s.given, frame or sys._getframe(2))
    if s.calls == 1 and tool is not None:
        sys.monitoring.set_local_events(tool, code, EVENT.LINE | EVENT.PY_RETURN)
    return LEAVE if s.calls >= OFTEN else None


def lined(code, line, frame=None):
    s = scopes.get(code)
    step = s.lines.get(line) if s else None
    if step is None:
        return LEAVE
    frame = frame or sys._getframe(2)
    before = places.get(id(frame))
    if before is not step:
        # Only what must come right after a step proves that it is done: lines that are left alone by now are not heard of.
        if before is not None and before.names and before.next is step:
            look(before, frame)
        places[id(frame)] = step
    step.seen += 1
    waits = step.seen < PATIENT and any(not b.told for b in step.before)
    return LEAVE if step.seen > OFTEN and not waits else None


def returned(code, _, value, frame=None):
    frame = frame or sys._getframe(2)
    step = places.pop(id(frame), None)
    if step is None:
        return None
    if step.kind == "back" and step.told <= OFTEN:
        said = describe(value) or many(value)
        tell(step, code, [["", *said]] if said else [])
    elif step.names:
        look(step, frame)
    return LEAVE if step.told >= OFTEN else None


def failed(kind, error, trace):
    """For each call that led there: the names on the line where it stands, with what they hold."""
    calls = []
    while trace:
        found = mine(trace.tb_frame.f_code.co_filename)
        if found:
            calls.append((trace.tb_frame, trace.tb_lineno, trace.tb_lasti, found))
        trace = trace.tb_next
    for call in calls[-4:]:
        values = held(*call)
        if values:
            write({"f": call[3][0], "l": call[1], "k": "crash", "v": values})


def held(frame, line, lasti, found):
    import ast

    code, (_, tree, all_) = frame.f_code, found
    spot = None
    if hasattr(code, "co_positions"):
        spot = next((p for i, p in enumerate(code.co_positions()) if i == lasti // 2), None)
    exact = whole = None
    for node in ast.walk(tree):
        if getattr(node, "end_lineno", None) and node.lineno <= line <= node.end_lineno:
            if spot and (node.lineno, node.end_lineno, node.col_offset, node.end_col_offset) == spot:
                exact = node
            elif isinstance(node, ast.stmt) and not hasattr(node, "body"):
                whole = node
    # The part that failed says most, and where it names nothing, its whole statement.
    values = seen_in(frame, exact) or seen_in(frame, whole)
    if not values:
        # Nothing on the line itself, as with `raise`: then what the function was given.
        given = code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]
        values = [v for v in (hold(frame, (name,)) for name in given) if v]
    return values[:8]


def seen_in(frame, tree):
    import ast

    names, seen = [], set()
    # `ast.walk` comes to `self.out` before it comes to the `self` in it.
    for node in ast.walk(tree) if tree else ():
        path = dotted(node) if isinstance(node, (ast.Name, ast.Attribute)) else None
        if path and path not in seen:
            seen.update(path[:i] for i in range(1, len(path) + 1))
            names.append((node.lineno, node.col_offset, path))
    # Of `x.shape[0]` it is `x` that tells something.
    return [v for v in (hold(frame, path) or hold(frame, path[:-1]) for *_, path in sorted(names)) if v]


def hold(frame, path):
    # What a module has, `torch.inf`, is the same always.
    value = reach(frame, path) if path and not isinstance(reach(frame, path[:1]), type(sys)) else None
    said = describe(value, True) or many(value)
    if not said and type(value) in (int, float, bool):
        said = (repr(value), "")
    return {"name": ".".join(path), "text": " ".join(s for s in said if s)} if said else None


# ── Listening ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def calm(f, otherwise=None):
    """Whatever goes wrong in here is no business of the program."""

    def quiet(*a):
        try:
            return f(*a)
        except Exception:
            return otherwise

    return quiet


LEAVE = EVENT = None


def anew():
    """Looks at every line again, as if it had never run: the next test begins."""
    global left
    left = EVENTS
    out.clear()
    places.clear()
    for s in scopes.values():
        if s:
            s.calls = 0
            for step in {*s.lines.values(), *([s.given] if s.given else [])}:
                step.seen, step.told, step.last = 0, 0, None
    if tool is not None:
        sys.monitoring.restart_events()


def begin(to, where):
    """From now on, for the files in the folder `where`."""
    global out, folder, tool, left, LEAVE, EVENT
    out, folder, left = to, os.path.realpath(where) if where else "", EVENTS
    if not folder:
        return
    before = sys.excepthook

    def hook(kind, error, trace):
        calm(failed)(kind, error, trace)
        before(kind, error, trace)

    sys.excepthook = hook
    monitoring = getattr(sys, "monitoring", None)
    if monitoring:
        LEAVE, EVENT = monitoring.DISABLE, monitoring.events
        tool = next(i for i in (4, 3) if monitoring.get_tool(i) is None)
        monitoring.use_tool_id(tool, "ocsr")
        monitoring.register_callback(tool, EVENT.PY_START, calm(started, LEAVE))
        monitoring.register_callback(tool, EVENT.LINE, calm(lined, LEAVE))
        monitoring.register_callback(tool, EVENT.PY_RETURN, calm(returned, LEAVE))
        monitoring.set_events(tool, EVENT.PY_START)
        return
    ways = {"line": calm(lambda f, _: lined(f.f_code, f.f_lineno, f)), "return": calm(lambda f, v: returned(f.f_code, 0, v, f))}

    def inside(frame, event, value):
        global left
        left -= 1
        if left < 0:
            return None
        if event in ways:
            ways[event](frame, value)
        return inside

    def outside(frame, event, _):
        global left
        left -= 1
        if left < 0:
            return sys.settrace(None) if isinstance(out, (str, int)) else None
        calm(started)(frame.f_code, 0, frame)
        s = scopes.get(frame.f_code)
        return inside if s and s.calls <= 20 else None

    sys.settrace(outside)
