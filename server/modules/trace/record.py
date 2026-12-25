# Runs a Python program and writes down what it does, one line at a time.
#
#   python -u record.py ROOT LIMIT program.py args…    1, 2: files for its output   3: the recording   4: "m" records more
#   python -u record.py ROOT LIMIT --test program.py FOLDER TEST    one test of pytest's, of which only the program is followed
#
# Only code inside ROOT is followed. Before each line the variables and everything they lead to are compared with how
# they were, and the differences are written as one line of JSON. shared/trace/objects.ts reads them:
#
#   ["f", path]                   a file; they are numbered from 0
#   ["c", name, resumed]          a call begins (or a generator goes on); what follows happens in it
#   ["r", value, how]             it ends: 0 returned, 1 gave a value and waits, 2 left by an exception
#   ["s", file, line, stop, variables, objects]   a step: this line is about to run
#        variables  {call: {name: value, or null when it is gone}}     objects  {number: [type, kind, content, total, more]}
#   ["o", 1 or 2, text]           output      ["x", type, text]  an exception begins      ["n", what, text]  a note
#   ["p"]  paused      ["e", code, text]  the end; with text, the exception that nobody caught
#
# A value is a number (an int), a list with one number (an object), or text whose first letter says what it is:
# "s" a string, "f" a float, "i" a large int, "b" True or False, "z" None, "q" anything else, in words.
#
# It must not be noticed: it never calls the program's own __repr__, __eq__ or properties, and it keeps nothing of the
# program's alive, so that __del__ and weak references work as they do without it.
import sys

ROOT, LIMIT = sys.argv[1], int(sys.argv[2])
TEST = sys.argv[5:7] if sys.argv[3] == "--test" else None
PROGRAM = sys.argv[4 if TEST else 3]

import builtins
import dis
import json
import os
import types
from operator import is_

MOST_ITEMS, MOST_OBJECTS, MOST_TEXT, MOST_CELLS = 200, 500, 400, 1024
write_json = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"), check_circular=False).encode
get = object.__getattribute__

data = open(3, "w", encoding="utf-8", errors="surrogatepass", newline="\n", buffering=1 << 16)
last_flush = 0.0
clock = __import__("time").perf_counter


def put(record):
    data.write(write_json(record) + "\n")


# ── Values ──────────────────────────────────────────────────────────────────

NoneType, function_types = type(None), (types.FunctionType, types.BuiltinFunctionType, types.MethodType, types.MethodWrapperType, types.WrapperDescriptorType, types.MethodDescriptorType)
simple = {int, float, str, bool, NoneType}
# Types of the library whose repr is short, exact and safe to ask for.
by_name = {complex, range, slice, type(...), type(NotImplemented)}
by_module = {"datetime", "decimal", "fractions", "uuid", "pathlib", "zoneinfo", "ipaddress", "_pydatetime", "_pydecimal", "pathlib._local"}


def shorten(text, n=MOST_TEXT):
    return text if len(text) <= n else text[:n] + "…"


def quoted(s):
    # Lone surrogates cannot be written as UTF-8.
    return shorten(s).encode("utf-8", "backslashreplace").decode("utf-8")


numbers = {}  # id → the number of an object we have shown, for as long as it can be reached
shown = {}  # number → what was written about it last
atoms = {}  # number → the items of a list that holds only simple values: comparing them by identity is fast
containers = {list, tuple, dict, set, frozenset}
things = set(containers)  # types whose values are always objects of their own
next_number = 1
reached, queue = set(), []
Enum = None


def atom(x, t):
    """A value that is written in place, or None when it is an object of its own."""
    if t is int:
        return x if -9007199254740991 <= x <= 9007199254740991 else "i" + (str(x) if x.bit_length() < 2000 else f"{'-' if x < 0 else ''}an integer of {x.bit_length()} bits")
    if t is str:
        return "s" + quoted(x)
    if t is float:
        return "f" + repr(x)
    if t is bool:
        return "bTrue" if x else "bFalse"
    if x is None:
        return "z"
    if t in things:
        return None
    if t is bytes or t is bytearray:
        return "q" + repr(bytes(x[:100])) + ("…" if len(x) > 100 else "")
    if t in function_types:
        if t is types.FunctionType and x.__closure__:
            return None
        name = getattr(x, "__name__", "?")
        return "q" + ("lambda" if name == "<lambda>" else name)
    if t in by_name or t.__module__ in by_module:
        try:
            return "q" + shorten(repr(x), 120)
        except Exception:
            return "q" + t.__name__
    if t is types.ModuleType:
        return "q" + x.__name__
    if issubclass(t, type):
        return "q" + type.__getattribute__(x, "__name__")
    if issubclass(t, Enum):
        return f"q{t.__name__}.{get(x, '_name_')}"
    if t.__module__ == "numpy" and hasattr(t, "item") and t.__name__ != "ndarray":
        v = x.item()
        return atom(v, type(v)) if type(v) in simple else "q" + shorten(str(v), 60)
    if issubclass(t, str):
        return "s" + quoted(str.__str__(x))
    if issubclass(t, float):
        return "f" + float.__repr__(x)
    if issubclass(t, int):
        return "i" + int.__repr__(x)
    things.add(t)
    return None


def ref(x):
    global next_number
    t = type(x)
    if t not in containers:
        a = atom(x, t)
        if a is not None:
            return a
    n = numbers.get(id(x))
    if n is None:
        if len(reached) >= MOST_OBJECTS:
            return "q" + t.__name__
        n = numbers[id(x)] = next_number
        next_number += 1
    if n not in reached:
        reached.add(n)
        queue.append((n, x, t))
    return [n]


def items_of(n, x, t, name, kind, iterate):
    """A list, a tuple, a set: its first items and how many there are."""
    size = len(x)
    if size <= MOST_ITEMS and t in containers:
        old = atoms.get(n)
        if old is not None and len(old) == size and all(map(is_, old, iterate(x))):
            return None  # the very same simple values as before
        now = tuple(iterate(x))
        if all(type(v) in simple for v in now):
            atoms[n] = now
            return [name, kind, [atom(v, type(v)) for v in now], size]
        atoms.pop(n, None)
        return [name, kind, [ref(v) for v in now], size]
    out = []
    for v in iterate(x):
        if len(out) >= MOST_ITEMS:
            break
        out.append(ref(v))
    return [name, kind, out, size]


def pairs_of(name, items, size):
    out = []
    for k, v in items:
        if len(out) >= MOST_ITEMS:
            break
        out.append([ref(k), ref(v)])
    return [name, "d", out, size]


def cells_of(x, name, shape, dtype):
    """The numbers of an array: all of a small one, a corner of a large one."""
    total = 1
    for n in shape:
        total *= n
    window = x
    if total > MOST_CELLS:
        window = x[tuple(slice(0, 24 if len(shape) > 1 else MOST_ITEMS) for _ in shape)] if len(shape) < 3 else x[(0,) * (len(shape) - 2)][:24, :24]
    flat = window.reshape(-1).tolist()
    return [name, "a", ["f" + repr(v) if type(v) is float else v if type(v) is int and abs(v) < 1 << 53 else ("bTrue" if v else "bFalse") if type(v) is bool else "q" + shorten(str(v), 40) for v in flat], total, {"shape": list(shape), "window": list(window.shape), "of": dtype}]


def slots_of(x, t):
    for c in t.__mro__:
        names = c.__dict__.get("__slots__", ())
        for name in (names,) if isinstance(names, str) else names:
            member = c.__dict__.get(name) or c.__dict__.get("_" + c.__name__.lstrip("_") + name)
            if type(member) is types.MemberDescriptorType:
                try:
                    yield name, member.__get__(x, t)
                except AttributeError:
                    pass


def fields_of(x, t, name):
    try:
        own = get(x, "__dict__")
    except AttributeError:
        own = {}
    found = [(k, v) for k, v in list(own.items()) if type(k) is str and not k.startswith("__")]
    if "_parameters" in own and "_modules" in own:  # a torch module keeps its parts in there
        found = [(k, v) for k, v in found if not k.startswith("_") and k != "training"] + list(own["_parameters"].items()) + list(own["_modules"].items())
    found += slots_of(x, t)
    return [name, "s", [[k, ref(v)] for k, v in found[:MOST_ITEMS]], len(found)]


mine = {}  # class → whether the program defines it


def is_mine(t):
    m = mine.get(t)
    if m is None:
        module = sys.modules.get(t.__module__)
        m = mine[t] = t.__module__ == "__main__" or belongs(getattr(module, "__file__", None) or "")
    return m


def describe(n, x, t):
    name = t.__name__
    if t is list or t is tuple:
        return items_of(n, x, t, name, "l", t.__iter__)
    if t is dict:
        return pairs_of(name, dict.items(x), len(x))
    if t is set or t is frozenset:
        return items_of(n, x, t, name, "u", t.__iter__)
    module = t.__module__
    if module == "numpy" and name == "ndarray":
        return cells_of(x, "ndarray", x.shape, str(x.dtype))
    if module == "torch" and name in ("Tensor", "Parameter") or module == "torch.nn.parameter":
        v = x.detach()
        return cells_of(v.cpu(), name, tuple(v.shape), str(v.dtype).replace("torch.", "") + (", grad" if x.requires_grad else ""))
    if module.startswith("pandas"):
        if name == "DataFrame":
            top = x.iloc[:12, :12]
            return [name, "t", [[str(c) for c in top.columns], [str(i) for i in top.index], [[shorten(str(v), 24) for v in row] for row in top.itertuples(index=False, name=None)]], len(x), {"shape": list(x.shape)}]
        if name == "Series":
            top = x.iloc[:30]
            return [name, "d", [["q" + shorten(str(k), 24), "q" + shorten(str(v), 24)] for k, v in top.items()], len(x), {"of": str(x.dtype)}]
        return [name, "q", shorten(name), 0]
    if t is types.GeneratorType or t is types.CoroutineType:
        f = x.gi_frame if t is types.GeneratorType else x.cr_frame
        busy = x.gi_running if t is types.GeneratorType else x.cr_running
        state = "finished" if f is None else "running" if busy else "not started" if f.f_lasti <= 0 or f.f_lineno == f.f_code.co_firstlineno else f"waits at line {f.f_lineno}"
        inside = [] if f is None or busy else [[k, ref(v)] for k, v in list(f.f_locals.items())[:MOST_ITEMS] if k[:1] != "."]
        return [f"{'generator' if t is types.GeneratorType else 'coroutine'} {x.__name__}", "g", inside, len(inside), {"state": state}]
    if t is types.FunctionType:  # one that remembers variables from where it was made
        held = []
        for k, cell in zip(x.__code__.co_freevars, x.__closure__):
            try:
                held.append([k, ref(cell.cell_contents)])
            except ValueError:
                pass
        return ["lambda" if x.__name__ == "<lambda>" else x.__name__, "c", held, len(held)]
    try:
        # Classes built on list, dict and friends: what they hold, under their own name.
        if issubclass(t, (list, tuple)):
            names = getattr(t, "_fields", None)
            if names and issubclass(t, tuple):
                return [name, "s", [[k, ref(v)] for k, v in zip(names, tuple.__iter__(x))], len(names)]
            return items_of(n, x, t, name, "l", list.__iter__ if issubclass(t, list) else tuple.__iter__)
        if issubclass(t, dict):
            return pairs_of(name, dict.items(x), dict.__len__(x))
        if issubclass(t, (set, frozenset)):
            return items_of(n, x, t, name, "u", set.__iter__ if issubclass(t, set) else frozenset.__iter__)
        if name == "deque" and module == "collections":
            return items_of(n, x, t, name, "l", t.__iter__)
        if issubclass(t, BaseException):
            f = fields_of(x, t, name)
            f[2].insert(0, ["args", ref(BaseException.args.__get__(x))])
            return f
        if name == "array" and module == "array":
            return [name, "l", [atom(v, type(v)) for v in x[:MOST_ITEMS].tolist()] if x.typecode not in "uw" else ["s" + x.tounicode()[:MOST_ITEMS]], len(x)]
        if is_mine(t):
            return fields_of(x, t, name)
    except Exception:
        pass
    return [name, "q", name, 0]


# ── Steps ───────────────────────────────────────────────────────────────────


class Call:
    __slots__ = ("number", "frame", "names", "values", "open")

    def __init__(self, number, frame):
        self.number, self.frame = number, frame
        self.names = {}  # name → what was written about it last
        self.values = None  # name → the value itself, while the call waits for another: its frame holds them too
        self.open = bool(frame.f_code.co_cellvars) or frame.f_code.co_name == "<module>"  # others can change its variables

    def look(self):
        f = self.frame
        now = dict(f.f_locals)
        if f.f_code.co_name == "<module>" and len(now) < len(f.f_globals):  # inside a comprehension, whose variable is all that f_locals knows
            now = {**f.f_globals, **now}
        self.values = {k: v for k, v in now.items() if visible(k, v)}


stack, calls, steps, since = [], 0, 0, 0
files = {}
output_seen = [0, 0]


def output():
    for i in (0, 1):
        size = os.fstat(i + 1).st_size
        if size > output_seen[i]:
            if output_seen[i] < 4 << 20:
                put(["o", i + 1, os.pread(i + 1, min(size - output_seen[i], 1 << 20), output_seen[i]).decode("utf-8", "replace")])
                if size - output_seen[i] > 1 << 20:
                    put(["n", "cut", "It printed too much. The rest of the output was not kept."])
            output_seen[i] = size


def visible(name, x):
    if name.startswith("__") and name.endswith("__") or name[:1] == ".":
        return False
    t = type(x)
    if t is types.ModuleType:
        return False
    # What `def` and `class` leave behind under its own name is no news, unless it remembers something.
    return not ((t is types.FunctionType and not x.__closure__ or t is type or isinstance(x, type)) and getattr(x, "__name__", None) == name)


def snapshot(current):
    global numbers, reached
    reached, variables, objects = set(), {}, {}
    for call in stack:
        if call is current or call.open or call.values is None:
            call.look()
        old, now, changed = call.names, {}, {}
        for name, x in call.values.items():
            now[name] = v = ref(x)
            if name not in old or old[name] != v:
                changed[name] = v
        if len(now) != len(old) or changed:
            for name in old:
                if name not in now:
                    changed[name] = None
        if changed:
            variables[call.number] = changed
            call.names = now
    for n, x, t in queue:  # it grows while it is read: everything that can be reached
        try:
            d = describe(n, x, t)
        except Exception:
            d = [t.__name__, "q", t.__name__, 0]
        if d is not None and shown.get(n) != d:
            objects[n] = shown[n] = d
    queue.clear()
    current.values = None  # it goes on now, and may let go of them
    if len(numbers) > len(reached):
        # What can no longer be reached is forgotten: its place in memory may soon belong to something else.
        numbers = {i: n for i, n in numbers.items() if n in reached}
        for n in [n for n in shown if n not in reached]:
            del shown[n]
            atoms.pop(n, None)
    return variables, objects


def step(call, line, stop=1, only_changes=False):
    global steps, since, last_flush
    output()
    variables, objects = snapshot(call)
    if only_changes and not variables and not objects:
        return
    put(["s", files[call.frame.f_code.co_filename], line, stop, variables, objects])
    steps += 1
    now = clock()
    if now - last_flush > 0.03:
        data.flush()
        last_flush = now
    if steps - since >= LIMIT:
        put(["p"])
        data.flush()
        if os.read(4, 1) != b"m":
            os._exit(0)
        since = steps


# ── Following the program ───────────────────────────────────────────────────

known = {}  # file name → whether it is the program's


def belongs(path):
    k = known.get(path)
    if k is None:
        full = os.path.realpath(path) if path and path[0] != "<" else ""
        k = known[path] = full.startswith(ROOT) and "/site-packages/" not in full and "/.venv/" not in full and full != HERE and not (TEST and os.path.basename(full) in SCAFFOLD)
    return k


HERE = os.path.realpath(__file__)
SCAFFOLD = {"tests.py", "_load.py", "conftest.py", "cases_runtime.py", "sql_runtime.py"}  # what comes with a problem is not the reader's code
SKIPPED = {"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>", "__annotate__"}  # part of the line they stand on
follow = {}  # code → whether to follow it
codes = {}  # code → its bytes, to see how a frame is left
NAMES = dis.opname


def followed(code):
    f = follow.get(code)
    if f is None:
        f = belongs(code.co_filename) and code.co_name not in SKIPPED and (code.co_flags & 2 != 0 if code.co_name != "<module>" else code.co_filename == PROGRAM)
        follow[code] = f
        if f and code.co_filename not in files:
            files[code.co_filename] = len(files)
            put(["f", os.path.relpath(os.path.realpath(code.co_filename), ROOT)])
    return f


def left(frame):
    """How a frame is being left: 0 it returns, 1 it yields or waits, 2 an exception leaves it."""
    code = frame.f_code
    raw = codes.get(code)
    if raw is None:
        raw = codes[code] = code.co_code
    name = NAMES[raw[frame.f_lasti]] if 0 <= frame.f_lasti < len(raw) else ""
    return 0 if name.startswith("RETURN") or name.startswith("INSTRUMENTED_RETURN") else 1 if "YIELD" in name or name in ("SEND", "RESUME") else 2


escaped = None  # the exception that left the program's code last, in words
raised = ""
raising = 0  # the exception on its way, by its id: holding on to it would keep every frame it went through


def on_call(frame, event, arg):
    global calls
    code = frame.f_code
    if event != "call" or not (follow[code] if code in follow else followed(code)):
        return None
    name = getattr(code, "co_qualname", code.co_name)
    resumed = bool(code.co_flags & 0x2A0) and frame.f_lineno != code.co_firstlineno
    put(["c", "top level" if name == "<module>" else name.replace("<locals>.", "").replace("<lambda>", "lambda"), int(resumed)])
    stack.append(Call(calls, frame))
    calls += 1
    return on_line


def on_line(frame, event, arg):
    global raising, raised, escaped
    if not stack or stack[-1].frame is not frame:
        return on_line
    call = stack[-1]
    if event == "line":
        if raising and sys.exc_info()[1] is None:
            raising = 0
        line = frame.f_lineno
        step(call, line, int(line not in declared or frame.f_code.co_name != "<module>"))
    elif event == "return":
        how, whole = left(frame), frame.f_code.co_name == "<module>"
        if how != 2:
            step(call, frame.f_lineno, 1, not whole or TEST is not None)  # what its last line did, if it did anything
        put(["r", None if how == 2 else brief(arg), how])
        stack.pop()
        if not stack:
            escaped = raised if how == 2 else None
        if stack and how != 2:
            above = stack[-1]
            above.values = None
            step(above, above.frame.f_lineno, int(frame.f_back is above.frame))  # not worth a stop when a library called it
    elif event == "exception":
        kind, x, _ = arg
        if id(x) != raising and kind not in (StopIteration, GeneratorExit, StopAsyncIteration):
            raising = id(x)
            output()
            raised = message(x)
            put(["x", kind.__name__, raised])
            raised = f"{kind.__name__}: {raised}" if raised else kind.__name__
    return on_line


declared = set()  # lines of the program that only introduce something: import, def, class, and the text that describes it


def declarations(tree):
    import ast

    for i, node in enumerate(tree.body):
        if isinstance(node, (ast.Import, ast.ImportFrom)) or i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            declared.update(range(node.lineno, node.end_lineno + 1))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            declared.update(range(min([node.lineno, *(d.lineno for d in node.decorator_list)]), node.body[0].lineno))


def message(x):
    try:
        if type(x).__str__ in (BaseException.__str__, KeyError.__str__, OSError.__str__, SyntaxError.__str__, UnicodeDecodeError.__str__, UnicodeEncodeError.__str__):
            return shorten(str(x), 300)
        return shorten(", ".join(str(a) for a in BaseException.args.__get__(x) if type(a) in simple), 300)
    except Exception:
        return ""


def brief(x, depth=0):
    """A returned value on one line."""
    t = type(x)
    a = atom(x, t)
    if a is not None:
        return a
    try:
        if t in (list, tuple, set, frozenset) and depth < 2:
            open_, close = {list: "[]", tuple: "()", set: "{}", frozenset: "{}"}[t]
            parts = [words(brief(v, depth + 1)) for v in list(t.__iter__(x))[:8]]
            return "q" + open_ + ", ".join(parts) + (", …" if len(x) > 8 else "," if t is tuple and len(x) == 1 else "") + close
        if t is dict and depth < 2:
            return "q{" + ", ".join(f"{words(brief(k, depth + 1))}: {words(brief(v, depth + 1))}" for k, v in list(x.items())[:6]) + (", …" if len(x) > 6 else "") + "}"
        if hasattr(t, "shape") and t.__module__.split(".")[0] in ("numpy", "torch", "pandas"):
            return f"q{t.__name__} {'×'.join(map(str, x.shape))}"
    except Exception:
        pass
    return "q" + (x.__name__ if t is types.FunctionType else t.__name__)


def words(v):
    return str(v) if type(v) is int else "None" if v == "z" else repr(v[1:]) if v[0] == "s" else v[1:]


# ── Start ───────────────────────────────────────────────────────────────────


def in_child():
    sys.settrace(None)
    stack.clear()
    try:
        os.close(3)
    except OSError:
        pass


def finish(code, why):
    sys.settrace(None)
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    output()
    put(["e", code, why])
    data.flush()


def one_test():
    """Runs a single test. pytest itself is loaded first, and nothing of it is followed."""
    import pytest

    folder, test = TEST
    os.chdir(folder)
    sys.path[0] = folder
    sys.dont_write_bytecode = True
    with open(PROGRAM, "rb") as f:
        try:
            declarations(compile(f.read(), PROGRAM, "exec", 0x400, dont_inherit=True))
        except SyntaxError:
            pass
    sys.settrace(on_call)
    code = pytest.main(["-s", "-p", "no:cacheprovider", "-p", "no:terminal", "--rootdir", folder, "--confcutdir", ROOT, "-c", os.devnull, "--override-ini", "python_files=*.py", test])
    finish(int(code), escaped)
    os._exit(0)


def main():
    global Enum, PROGRAM
    import enum

    Enum = enum.Enum
    if TEST:
        return one_test()
    sys.argv = [PROGRAM, *sys.argv[4:]]
    sys.path[0] = os.path.dirname(PROGRAM)
    if hasattr(os, "register_at_fork"):
        os.register_at_fork(after_in_child=in_child)
    module = types.ModuleType("__main__")
    module.__file__, module.__builtins__ = PROGRAM, builtins
    module.__package__ = os.environ.pop("OCSR_PACKAGE", None)  # what `from . import x` is relative to
    code, why, recorder = 0, None, sys.modules["__main__"]  # held, or everything above would be taken apart
    sys.modules["__main__"] = module
    try:
        with open(PROGRAM, "rb") as f:
            text = f.read()
        body = compile(text, PROGRAM, "exec", dont_inherit=True)
        declarations(compile(text, PROGRAM, "exec", 0x400, dont_inherit=True))  # 0x400: only the tree
        sys.settrace(on_call)
        try:
            exec(body, module.__dict__)
        finally:
            sys.settrace(None)
    except SystemExit as e:
        code = e.code if type(e.code) is int else 0 if e.code is None else 1
        if code == 1 and type(e.code) is not int:
            print(e.code, file=sys.stderr)
    except BaseException as e:
        code, why = 1, f"{type(e).__name__}: {message(e)}".removesuffix(": ") if sys.version_info > (3, 9) else type(e).__name__
        tb = e.__traceback__
        while tb and os.path.realpath(tb.tb_frame.f_code.co_filename) == HERE:
            tb = tb.tb_next
        if isinstance(e, SyntaxError) and not stack and calls == 0:
            tb = None
        sys.excepthook(type(e), e.with_traceback(tb), tb)
    finally:
        sys.settrace(None)
    # Threads and exit handlers may still print.
    import atexit
    import threading

    for t in threading.enumerate():
        if t is not threading.current_thread() and not t.daemon:
            t.join()
    atexit._run_exitfuncs()
    finish(code, why)
    del recorder
    os._exit(code)


if sys.platform == "win32" or not hasattr(os, "pread"):
    raise SystemExit("The recorder needs Linux or macOS.")
main()
