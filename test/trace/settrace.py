# A second, plain look at a Python program, to hold the recorder against: everything is written out again at every line.
#
#   python3 settrace.py OUT ROOT LIMIT program.py args…
#
# Each line of OUT is an event: [what, frames, objects, more]   what: line, return, back (in the caller), exception
#   frames   innermost first: [number, name, line, {variable: value}]      objects   {id: [type, kind, parts]}
# A value is its repr, or a list with the id of an object.
import collections, dis, enum, json, os, sys, types

out, ROOT, LIMIT, PROGRAM = open(sys.argv[1], "w", encoding="utf-8", errors="backslashreplace"), sys.argv[2], int(sys.argv[3]), sys.argv[4]
SIMPLE = {int, float, str, bool, complex, bytes, bytearray, range, slice, type(None), type(...), type(NotImplemented)}
LIBRARY = {"datetime", "decimal", "fractions", "uuid", "pathlib", "zoneinfo", "ipaddress", "pathlib._local", "_pydatetime", "_pydecimal"}
FUNCTIONS = (types.FunctionType, types.BuiltinFunctionType, types.MethodType, types.MethodWrapperType, types.WrapperDescriptorType, types.MethodDescriptorType)
PARTS_OF_LINES = {"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>", "__annotate__"}
numbers, calls, events, failing, raised = {}, 0, 0, set(), []  # what was raised is held on to, so that no id comes twice


def mine(code):
    return code.co_filename[0] != "<" and os.path.realpath(code.co_filename).startswith(ROOT) and code.co_name not in PARTS_OF_LINES and (code.co_flags & 2 or code.co_name == "<module>" and code.co_filename == PROGRAM)


def ref(x, objects):
    t = type(x)
    if t in SIMPLE or t.__module__ in LIBRARY:
        return repr(x)
    if t.__module__ == "numpy" and t.__name__ != "ndarray" and hasattr(t, "item"):
        return repr(x.item())
    if issubclass(t, enum.Enum):
        return f"{t.__name__}.{x._name_}" if x._name_ else f"{t.__name__}({x._value_})"
    for base in (int, float, str):
        if issubclass(t, base):
            return base.__repr__(x)
    if issubclass(t, (type, types.ModuleType, *FUNCTIONS)) and not (t is types.FunctionType and x.__closure__):
        return x.__name__.replace("<lambda>", "lambda")
    if id(x) not in objects:
        objects[id(x)] = None  # it may lead back to itself
        objects[id(x)] = parts(x, t, lambda v: ref(v, objects))
    return [id(x)]


def parts(x, t, ref):
    named = next((c.__dict__["_fields"] for c in t.__mro__ if "_fields" in c.__dict__), None) if issubclass(t, tuple) else None
    for base, kind in ((list, "list"), (tuple, "list"), (collections.deque, "list"), (set, "set"), (frozenset, "set")):
        if issubclass(t, base) and not named:
            return [t.__name__, kind, [ref(v) for v in base.__iter__(x)]]
    if issubclass(t, dict):
        return [t.__name__, "dict", [[ref(k), ref(v)] for k, v in dict.items(x)]]
    if t.__module__ == "numpy" and t.__name__ == "ndarray":
        return ["ndarray", "cells" if x.size <= 1024 else "other", [repr(v) for v in x.reshape(-1).tolist()] if x.size <= 1024 else [], list(x.shape)]
    if t is types.FunctionType:
        cells = [(k, c) for k, c in zip(x.__code__.co_freevars, x.__closure__) if c != types.CellType()]
        return [x.__name__.replace("<lambda>", "lambda"), "fields", [[k, ref(c.cell_contents)] for k, c in cells]]
    if t in (types.GeneratorType, types.CoroutineType):
        f, running = (x.gi_frame, x.gi_running) if t is types.GeneratorType else (x.cr_frame, x.cr_running)
        return [f"{t.__name__} {x.__name__}", "fields", [] if f is None or running else [[k, ref(v)] for k, v in f.f_locals.items() if k[0] != "."]]
    if named:
        return [t.__name__, "fields", [[k, ref(v)] for k, v in zip(named, tuple.__iter__(x))]]
    if t.__module__ != "__main__" and not os.path.realpath(getattr(sys.modules.get(t.__module__), "__file__", None) or "/").startswith(ROOT) and not issubclass(t, BaseException):
        return [t.__name__, "other", []]
    fields = [["args", ref(BaseException.args.__get__(x))]] if issubclass(t, BaseException) else []
    for k, v in getattr(x, "__dict__", {}).items() if t.__getattribute__ is object.__getattribute__ else object.__getattribute__(x, "__dict__").items():
        fields.append([k, ref(v)])
    for c in t.__mro__:
        for k, member in list(c.__dict__.items()):
            if type(member) is types.MemberDescriptorType and k[:2] != "__" and issubclass(c, object) and c.__module__ == t.__module__ != "builtins":
                try:
                    fields.append([k, ref(member.__get__(x))])
                except AttributeError:
                    pass
    return [t.__name__, "fields", fields]


def shown(k, v):
    t = type(v)
    named = issubclass(t, type) or t is types.FunctionType and not v.__closure__
    return not (k[:2] == k[-2:] == "__" or k[0] == "." or t is types.ModuleType or named and v.__name__ == k)


def note(what, frame, more=None):
    global events
    frames, objects = [], {}
    while frame:
        if frame in numbers:
            frames.append([numbers[frame], frame.f_code.co_qualname, frame.f_lineno, {k: ref(v, objects) for k, v in ({**frame.f_globals, **frame.f_locals} if frame.f_code.co_name == "<module>" else dict(frame.f_locals)).items() if shown(k, v)}])
        frame = frame.f_back
    out.write(json.dumps([what, frames, objects, more]) + "\n")
    events += 1
    if events >= LIMIT:
        out.flush()
        os._exit(0)


def trace(frame, event, arg):
    global calls
    if event == "call":
        if not mine(frame.f_code):
            return None
        numbers[frame] = calls
        calls += 1
    elif event == "line":
        failing.discard(frame)
        note("line", frame)
    elif event == "exception":
        failing.add(frame)
        if arg[0] not in (StopIteration, GeneratorExit, StopAsyncIteration):
            raised.append(arg[1])
            note("exception", frame, [arg[0].__name__, id(arg[1]), str(arg[1]) if arg[0].__str__ in (BaseException.__str__, KeyError.__str__, OSError.__str__) else None])
    elif event == "return":
        left = arg is None and (frame in failing or dis.opname[frame.f_code.co_code[frame.f_lasti]] == "RERAISE")
        note("return", frame, None if left else [ref(arg, {})])
        del numbers[frame]
        failing.discard(frame)
        above = frame.f_back
        while above and above not in numbers:
            above = above.f_back
        if above and not left:
            note("back", above)
    return trace


sys.argv, sys.path[0] = sys.argv[4:], os.path.dirname(PROGRAM)
module = types.ModuleType("__main__")
module.__file__, own, sys.modules["__main__"] = PROGRAM, sys.modules["__main__"], module
try:
    code = compile(open(PROGRAM, "rb").read(), PROGRAM, "exec", dont_inherit=True)
    sys.settrace(trace)
    exec(code, module.__dict__)
finally:
    sys.settrace(None)
    out.close()
