# Runs a Python program and writes down what it does, one line at a time.
#
#   python -u record.py ROOT LIMIT program.py args…    1, 2: the end of a file, 5: the same to read   3: the recording   4: "m" records more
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
# It must not be noticed: it never calls the program's own __repr__, __eq__, __len__ or properties, not even through
# isinstance, hash or ==, and it keeps nothing of the program's alive, so that __del__ and weak references work as they
# do without it.
import sys

ROOT, LIMIT = sys.argv[1], int(sys.argv[2])
TEST = sys.argv[5:7] if sys.argv[3] == "--test" else None
PROGRAM = sys.argv[4 if TEST else 3]

import builtins
import codecs
import dis
import fcntl
import json
import os
import resource
import types
from collections import deque
from itertools import islice
from operator import is_

MOST_ITEMS, MOST_OBJECTS, MOST_TEXT, MOST_CELLS = 200, 500, 400, 1024
write_json = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"), check_circular=False).encode
get = object.__getattribute__
name_of, module_of = type.__dict__["__name__"].__get__, type.__dict__["__module__"].__get__  # a class of the program may answer for itself

HIGH = min(900, resource.getrlimit(resource.RLIMIT_NOFILE)[0] // 2)


def aside(fd, close=True):
    """The same file under a high number: the first one the program opens is to be 3, as it is without us."""
    high = fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, HIGH)
    if close:
        os.close(fd)
    return high


streams = aside(1, False), aside(2, False)
recording, control, printed = aside(3), aside(4), aside(5)
data = open(recording, "w", encoding="utf-8", errors="surrogatepass", newline="\n", buffering=1 << 16)


def put(record):
    data.write(write_json(record) + "\n")


# ── Values ──────────────────────────────────────────────────────────────────

# Types are told apart by their id: a class may have an __eq__ and a __hash__ of its own.
function_types = set(map(id, (types.FunctionType, types.BuiltinFunctionType, types.MethodType, types.MethodWrapperType, types.WrapperDescriptorType, types.MethodDescriptorType)))
simple = set(map(id, (int, float, str, bool, type(None))))
# Types of the library whose repr is short, exact and safe to ask for.
by_type = set(map(id, (complex, range, slice, type(...), type(NotImplemented))))
by_module = {"datetime", "decimal", "fractions", "uuid", "pathlib", "zoneinfo", "ipaddress", "_pydatetime", "_pydecimal", "pathlib._local"}


def shorten(text, n=MOST_TEXT):
    return text if len(text) <= n else text[:n] + "…"


def quoted(s):
    s = shorten(s)
    try:
        s.encode()
        return "s" + s
    except UnicodeEncodeError:  # half a character cannot be sent
        return "q" + repr(s)


numbers = {}  # id → the number of an object we have shown, for as long as it can be reached
shown = {}  # number → what was written about it last
atoms = {}  # number → the items of a list that holds only simple values: comparing them by identity is fast
containers = {id(t): t for t in (list, tuple, dict, set, frozenset)}
things = dict(containers)  # types whose values are always objects of their own
next_number = 1
reached, queue = set(), []
Enum = None


def atom(x, t):
    """A value that is written in place, or None when it is an object of its own."""
    if t is int:  # a copy, for a program can count who holds an object
        return x ^ 0 if -9007199254740991 <= x <= 9007199254740991 else "i" + (str(x) if x.bit_length() < 2000 else f"{'-' if x < 0 else ''}an integer of {x.bit_length()} bits")
    if t is str:
        return quoted(x)
    if t is float:
        return "f" + repr(x)
    if t is bool:
        return "bTrue" if x else "bFalse"
    if x is None:
        return "z"
    if id(t) in things:
        return None
    if t is bytes or t is bytearray:
        text = repr(bytes(x[:100])) + ("…" if len(x) > 100 else "")
        return "q" + (text if t is bytes else f"bytearray({text})")
    if id(t) in function_types:
        if t is types.FunctionType and x.__closure__:
            return None
        name = getattr(x, "__name__", "?")
        return "q" + ("lambda" if name == "<lambda>" else name)
    module = module_of(t)
    if id(t) in by_type or type(module) is str and module in by_module:
        try:
            return "q" + shorten(repr(x), 120)
        except Exception:
            return "q" + name_of(t)
    if t is types.ModuleType:
        return "q" + x.__name__
    if issubclass(t, type):
        return "q" + name_of(x)
    if issubclass(t, Enum):
        name = get(x, "_name_")
        return f"q{name_of(t)}.{name}" if name else f"q{name_of(t)}({get(x, '_value_')!r})"  # flags, none of which is set
    if module == "numpy" and hasattr(t, "item") and name_of(t) != "ndarray":
        v = x.item()
        return atom(v, type(v)) if id(type(v)) in simple else "q" + shorten(str(v), 60)
    if issubclass(t, str):
        return quoted(str.__str__(x))
    if issubclass(t, float):
        return "f" + float.__repr__(x)
    if issubclass(t, int):
        return "i" + int.__repr__(x)
    things[id(t)] = t
    return None


def ref(x):
    global next_number
    t = type(x)
    if id(t) not in containers:
        a = atom(x, t)
        if a is not None:
            return a
    n = numbers.get(id(x))
    if n is None:
        if len(reached) >= MOST_OBJECTS:
            return "q" + name_of(t)
        n = numbers[id(x)] = next_number
        next_number += 1
    if n not in reached:
        reached.add(n)
        queue.append((n, x, t))
    return [n]


def items_of(n, x, name, kind, base):
    """A list, a tuple, a set: its first items and how many there are."""
    size = base.__len__(x)
    if size <= MOST_ITEMS and type(x) is base:
        old = atoms.get(n)
        if old is not None and len(old) == size and all(map(is_, old, base.__iter__(x))):
            return None  # the very same simple values as before
        now = tuple(base.__iter__(x))
        if simple.issuperset(map(id, map(type, now))):
            atoms[n] = now
            return [name, kind, [atom(v, type(v)) for v in now], size]
        atoms.pop(n, None)
        return [name, kind, [ref(v) for v in now], size]
    return [name, kind, [ref(v) for v in islice(base.__iter__(x), MOST_ITEMS)], size]


def pairs_of(x, name):
    return [name, "d", [[ref(k), ref(v)] for k, v in islice(dict.items(x), MOST_ITEMS)], dict.__len__(x)]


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
    found = [(k, v) for k, v in list(own.items()) if type(k) is str and k != "__orig_class__"]
    if "_parameters" in own and "_modules" in own:  # a torch module keeps its parts in there
        found = [(k, v) for k, v in found if not k.startswith("_") and k != "training"] + list(own["_parameters"].items()) + list(own["_modules"].items())
    found += slots_of(x, t)
    return [name, "s", [[k, ref(v)] for k, v in found[:MOST_ITEMS]], len(found)]


mine = {}  # id of a class → whether the program defines it. Such a class is kept in `things`


def is_mine(t):
    m = mine.get(id(t))
    if m is None:
        module = module_of(t)
        m = mine[id(t)] = module == "__main__" or belongs(getattr(sys.modules.get(module), "__file__", None) or "")
    return m


def describe(n, x, t):
    name = name_of(t)
    if t is list or t is tuple:
        return items_of(n, x, name, "l", t)
    if t is dict:
        return pairs_of(x, name)
    if t is set or t is frozenset:
        return items_of(n, x, name, "u", t)
    module = module_of(t)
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
            return items_of(n, x, name, "l", list if issubclass(t, list) else tuple)
        if issubclass(t, dict):
            return pairs_of(x, name)
        if issubclass(t, (set, frozenset)):
            return items_of(n, x, name, "u", set if issubclass(t, set) else frozenset)
        if issubclass(t, deque):
            return items_of(n, x, name, "l", deque)
        if issubclass(t, BaseException):
            name, kind, fields, size = fields_of(x, t, name)
            return [name, kind, [["args", ref(BaseException.args.__get__(x))], *fields], size + 1]
        if name == "array" and module == "array":
            return [name, "l", [atom(v, type(v)) for v in x[:MOST_ITEMS].tolist()] if x.typecode not in "uw" else ["s" + x.tounicode()[:MOST_ITEMS]], len(x)]
        if is_mine(t):
            return fields_of(x, t, name)
    except Exception:
        pass
    return [name, "q", name, 0]


# ── Steps ───────────────────────────────────────────────────────────────────


class Call:
    __slots__ = ("number", "frame", "names", "seen")

    def __init__(self, number, frame):
        self.number, self.frame = number, frame
        self.names = {}  # name → what was written about it last
        self.seen = False  # whether it has had a step

    def values(self):
        """Its variables, name → value. Nobody may keep them: a program can count who holds an object."""
        f = self.frame
        now = dict(f.f_locals)
        if f.f_code.co_name == "<module>" and len(now) < len(f.f_globals):  # inside a comprehension, whose variable is all that f_locals knows
            now = {**f.f_globals, **now}
        return {k: v for k, v in now.items() if visible(k, v)}


stack, calls, steps, since = [], 0, 0, 0
files = {}
output_seen, MOST_OUTPUT = 0, 4 << 20
decode = [codecs.getincrementaldecoder("utf-8")("replace").decode for _ in streams]


def said(stream, to):
    global output_seen
    if to > output_seen:
        put(["o", stream + 1, decode[stream](os.read(printed, to - output_seen))])
        output_seen = to


def output():
    """What was printed since the last look. Whoever wrote last stands at the end of the file."""
    global output_seen
    size = os.fstat(printed).st_size
    if size == output_seen:
        return
    if size < output_seen:  # it has emptied the file: /dev/stdout opened anew
        output_seen = os.lseek(printed, 0, os.SEEK_SET)
    if output_seen >= MOST_OUTPUT:
        output_seen = os.lseek(printed, size, os.SEEK_SET)
        return
    first, second = (os.lseek(s, 0, os.SEEK_CUR) for s in streams)
    said(first > second, min(first, second, MOST_OUTPUT))
    said(second > first, min(size, MOST_OUTPUT))
    if size >= MOST_OUTPUT:
        put(["n", "cut", "It printed too much. The rest of the output was not kept."])


def visible(name, x):
    if name.startswith("__") and name.endswith("__") or name[:1] == ".":
        return False
    t = type(x)
    if t is types.ModuleType:
        return False
    # What `def` and `class` leave behind under its own name is no news, unless it remembers something.
    return not (t is types.FunctionType and not x.__closure__ and x.__name__ == name or issubclass(t, type) and name_of(x) == name)


def snapshot():
    global numbers, reached
    reached, variables, objects = set(), {}, {}
    for call in stack:
        old, now, changed = call.names, {}, {}
        for name, x in call.values().items():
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
            d = [name_of(t), "q", name_of(t), 0]
        if d is not None and shown.get(n) != d:
            objects[n] = shown[n] = d
    queue.clear()
    if len(numbers) > len(reached):
        # What can no longer be reached is forgotten: its place in memory may soon belong to something else.
        numbers = {i: n for i, n in numbers.items() if n in reached}
        for n in [n for n in shown if n not in reached]:
            del shown[n]
            atoms.pop(n, None)
    return variables, objects


def step(call, line, stop=1, only_changes=False):
    global steps, since
    output()
    variables, objects = snapshot()
    if only_changes and not variables and not objects:
        return
    put(["s", files[call.frame.f_code.co_filename], line, stop, variables, objects])
    call.seen = True
    steps += 1
    data.flush()  # at once: the next line may be its last
    if steps - since >= LIMIT:
        put(["p"])
        data.flush()
        if os.read(control, 1) != b"m":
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
    if stack and not stack[-1].seen:  # a generator that goes on in the middle of a line, and there waits for another
        step(stack[-1], stack[-1].frame.f_lineno, 0)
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
        step(call, frame.f_lineno, int(call.seen), call.seen and (how == 2 or not whole or TEST is not None))  # what its last line did, if it did anything
        put(["r", None if how == 2 else brief(arg), how])
        stack.pop()
        if not stack:
            escaped = raised if how == 2 else None
        if stack and how != 2:
            above = stack[-1]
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
        return shorten(", ".join(str(a) for a in BaseException.args.__get__(x) if id(type(a)) in simple), 300)
    except Exception:
        return ""


def brief(x, depth=0):
    """A returned value on one line."""
    t = type(x)
    a = atom(x, t)
    if a is not None:
        return a
    try:
        if id(t) in containers and depth < 2:
            if t is dict:
                return "q{" + ", ".join(f"{words(brief(k, depth + 1))}: {words(brief(v, depth + 1))}" for k, v in islice(x.items(), 6)) + (", …" if len(x) > 6 else "") + "}"
            open_, close = "[]" if t is list else "()" if t is tuple else "{}"
            parts = [words(brief(v, depth + 1)) for v in islice(x, 8)]
            return "q" + open_ + ", ".join(parts) + (", …" if len(x) > 8 else "," if t is tuple and len(x) == 1 else "") + close
        if module_of(t).split(".")[0] in ("numpy", "torch", "pandas") and hasattr(t, "shape"):
            return f"q{name_of(t)} {'×'.join(map(str, x.shape))}"
    except Exception:
        pass
    return "q" + (x.__name__ if t is types.FunctionType else name_of(t))


def words(v):
    return str(v) if type(v) is int else "None" if v == "z" else repr(v[1:]) if v[0] == "s" else v[1:]


# ── Start ───────────────────────────────────────────────────────────────────


in_child = False


def forked():
    global in_child
    in_child = True
    sys.settrace(None)
    stack.clear()
    for fd in (*streams, recording, control, printed):
        os.close(fd)


def finish(code, why):
    sys.settrace(None)
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    if in_child:
        return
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
    sys.argv = [os.path.relpath(PROGRAM), *sys.argv[4:]]
    sys.path[0] = os.path.dirname(PROGRAM)
    os.register_at_fork(after_in_child=forked)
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
