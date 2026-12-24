"""The names a block of Python binds, and the names it needs from outside.

A lesson's program is spread over several blocks, and a block often uses what another one defines. This reads
the syntax tree of each block and follows Python's scoping rules, because a loop variable of a comprehension
or a parameter of a function is not a name the block needs. From the course website's tools (fpasite/pynames.py).

Input, as JSON: lessons, each a list of [is it a plain block, code]. Output: the same lists, each entry null
(not Python that parses) or an object; `cls` names the class whose further methods the block shows.
"""
import ast
import builtins
import json
import sys

BUILTINS = frozenset(dir(builtins)) | {"__name__", "__file__", "__doc__", "__builtins__", "__spec__", "__annotations__", "__class__"}
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
COMPOUND = (ast.For, ast.AsyncFor, ast.While, ast.If, ast.With, ast.AsyncWith, ast.Try, ast.Match) + ((ast.TryStar,) if hasattr(ast, "TryStar") else ())


class Scope(ast.NodeVisitor):
    """The names one scope binds, those it reads at once, and those its functions read when they are called."""

    def __init__(self):
        self.binds, self.reads, self.late, self.outer = set(), set(), set(), set()

    def visit_Name(self, n):
        (self.reads if isinstance(n.ctx, ast.Load) else self.binds).add(n.id)

    def visit_Global(self, n):
        self.outer.update(n.names)

    visit_Nonlocal = visit_Global

    def visit_Import(self, n):
        self.binds.update((a.asname or a.name).split(".")[0] for a in n.names)

    def visit_ImportFrom(self, n):
        self.binds.update(a.asname or a.name for a in n.names if a.name != "*")

    def named(self, n):
        name = getattr(n, "name", None) or getattr(n, "rest", None)
        if name:
            self.binds.add(name)
        self.generic_visit(n)

    visit_ExceptHandler = visit_MatchAs = visit_MatchStar = visit_MatchMapping = named

    def visit_FunctionDef(self, n):
        self.visit_Lambda(n)
        self.binds.add(n.name)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, n):
        a = n.args
        params = [*a.posonlyargs, *a.args, *a.kwonlyargs, *(x for x in (a.vararg, a.kwarg) if x)]
        for d in [*getattr(n, "decorator_list", []), *a.defaults, *(d for d in a.kw_defaults if d), *(p.annotation for p in params if p.annotation), *([n.returns] if getattr(n, "returns", None) else [])]:
            self.visit(d)
        inner = Scope()
        for stmt in n.body if isinstance(n.body, list) else [n.body]:
            inner.visit(stmt)
        inner.binds.update(p.arg for p in params)
        self.late |= (inner.reads | inner.late) - (inner.binds - inner.outer)

    def visit_ClassDef(self, n):
        for d in [*n.decorator_list, *n.bases, *(k.value for k in n.keywords)]:
            self.visit(d)
        inner = Scope()
        for stmt in n.body:
            inner.visit(stmt)
        self.reads |= inner.reads - inner.binds          # a class body runs at once; its methods do not see its names
        self.late |= inner.late
        self.binds.add(n.name)

    def comprehension(self, n):
        inner = Scope()
        for k, g in enumerate(n.generators):
            (self if k == 0 else inner).visit(g.iter)    # the first iterable runs outside
            inner.visit(g.target)
            for cond in g.ifs:
                inner.visit(cond)
        for e in [n.key, n.value] if isinstance(n, ast.DictComp) else [n.elt]:
            inner.visit(e)
        walrus = {w.target.id for w in ast.walk(n) if isinstance(w, ast.NamedExpr)}   # := binds in the scope around
        self.binds |= walrus
        self.reads |= inner.reads - inner.binds
        self.late |= inner.late - (inner.binds - walrus)

    visit_ListComp = visit_SetComp = visit_GeneratorExp = visit_DictComp = comprehension


def names(code):
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return None
    defines, needs, data, touched, late, modules, stars, classes = set(), set(), set(), set(), set(), set(), set(), []
    for stmt in tree.body:
        s = Scope()
        if isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name):
            s.reads.add(stmt.target.id)
        s.visit(stmt)
        # A loop or a branch may bind a name before it reads it. `class Tree(Tree)` reads the old Tree first.
        needs |= s.reads - defines - (s.binds if isinstance(stmt, COMPOUND) else set())
        touched |= s.reads
        defines |= s.binds
        if not isinstance(stmt, (*FUNCTIONS, ast.ClassDef, ast.Import, ast.ImportFrom)):
            data |= s.binds                              # a later block may change these in place
        if isinstance(stmt, ast.ClassDef):
            classes.append(stmt.name)
        late |= s.late
        defines.update(name for n in ast.walk(stmt) if isinstance(n, ast.Global) for name in n.names)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            modules.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            modules.add(n.module.split(".")[0])
            if any(a.name == "*" for a in n.names):
                stars.add(n.module)
    needs = (needs | (late - defines)) - BUILTINS
    return {"defines": sorted(defines), "needs": sorted(needs), "data": sorted(data), "touched": sorted(touched), "modules": sorted(modules), "stars": sorted(stars), "cls": "", "last": classes[-1] if classes else ""}


def methods(code, cls):
    """A block that shows more methods of a class, indented as in its body: it needs the class and defines it anew."""
    first = next((line for line in code.split("\n") if line.strip() and not line.lstrip().startswith("#")), "")
    if not first.startswith((" ", "\t")) or not any(line.lstrip().startswith(("def ", "async def ")) for line in code.split("\n")):
        return None
    out = names(f"class {cls}({cls}):\n{code}")
    return out and {**out, "cls": cls}


def lesson(blocks):
    out, cls = [], ""
    for plain, code in blocks:
        n = names(code)
        if plain and n is None and cls:
            n = methods(code, cls)
        elif plain and n and n["last"]:
            cls = n["last"]
        out.append(n)
    return out


if __name__ == "__main__":
    # The words are UTF-8 whatever the machine's own setting, and a block's warnings are not ours to print.
    import warnings
    warnings.simplefilter("ignore")
    result = {"std": sorted(sys.stdlib_module_names), "lessons": [lesson(b) for b in json.loads(sys.stdin.buffer.read())]}
    sys.stdout.buffer.write(json.dumps(result).encode())
