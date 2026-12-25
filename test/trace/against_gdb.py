# Runs inside gdb, started by against-gdb.ts. Stops where the recorder stops and writes down what gdb knows there:
#
#   ["t", type, leaves]              how a type falls apart: [path, bytes from the start, size, first bit, bits, kind, names of an enum];
#                                    kind n: "path=Case" of one of Rust's enums, and where the number that says so stands
#   ["v", number, type, values]      a content; each value is one letter and text: i integer, f float, L long float, c complex,
#                                    x bytes, ~ nobody has written this, ~hex only some of its bytes were written, o optimised away, ! gdb cannot say
#   ["s", address, frames, globals, stack pointer]  a stop. A frame is [function, line, inlined, variables]; a variable is
#                                    [name, address or null, content, line, parameter, hidden by an inner one, what gdb's
#                                    printer for a type of the library makes of it: its simple parts in order, or null;
#                                    for a pointer where it leads, and the text there in hex]
#   ["m", [content of memory]]       what the recorder shows of the heap at this stop: the bytes at the places asked for
#   ["i", process]                   the program
#   ["e", why]                       the end
import itertools
import json
import os
import re
import struct
import traceback

import gdb

job = json.load(open(os.environ["OCSR_JOB"]))
out = open(job["out"], "w", buffering=1 << 20)
POISON, MOST, DEEPEST = 0xA5, 200, 12
points, after, functions, ask = set(job["points"]), set(job["after"]), sorted(job["functions"]), job["ask"]
own_files = set(job["files"])


def put(x):
    out.write(json.dumps(x, separators=(",", ":")) + "\n")


def function_at(pc):
    lo, hi = 0, len(functions)
    while lo < hi:
        m = (lo + hi) // 2
        if functions[m][0] <= pc:
            lo = m + 1
        else:
            hi = m
    return functions[lo - 1] if lo and pc < functions[lo - 1][1] else None


# ── Types ───────────────────────────────────────────────────────────────────

FLOATS = {2: "e", 4: "f", 8: "d"}


def scalar(t):
    c = t.code
    if c == gdb.TYPE_CODE_FLT:
        return "f" if t.sizeof in FLOATS and "bf" not in t.name and "bfloat" not in t.name else "L"
    if c == gdb.TYPE_CODE_COMPLEX:
        return "c"
    if c in (gdb.TYPE_CODE_INT, gdb.TYPE_CODE_CHAR):
        return "i" if t.is_signed else "u"
    if c in (gdb.TYPE_CODE_BOOL, gdb.TYPE_CODE_PTR, gdb.TYPE_CODE_REF, gdb.TYPE_CODE_RVALUE_REF):
        return "u"
    if c in (gdb.TYPE_CODE_MEMBERPTR, gdb.TYPE_CODE_METHODPTR):
        return "m"
    if c == gdb.TYPE_CODE_ENUM:
        return "E" if t.is_signed else "e"
    return "D" if c == gdb.TYPE_CODE_DECFLOAT else "x"


def leaves(t, value, path="", at=0, depth=0, bit=0, bits=0, to=None):
    """Everything of simple type inside a type. `value` is there for the parts whose place only the object knows."""
    to = [] if to is None else to
    if rust and value is not None:
        t = value.type  # with the cases that the enums in it are in
    t = t.strip_typedefs()
    if len(to) > 4000 or depth > 12:
        return to
    if t.code in (gdb.TYPE_CODE_STRUCT, gdb.TYPE_CODE_UNION):
        case = chosen(t)
        if case:
            mark = t.fields()[0]
            to.append([f"{path}={case.name}", at, t.sizeof, 0, 0, "n", [at + mark.bitpos // 8, mark.type.sizeof], t])
        for f in t.fields():
            if f.type is not None and case and f.name is None or not hasattr(f, "bitpos") and not f.is_base_class or f.type is None or f.name and f.name.startswith("_vptr"):
                continue
            where, name = getattr(f, "bitpos", None), "" if f.is_base_class else f.name or ""
            if f.is_base_class and (where is None or t.dynamic or virtual(t)):
                try:
                    where = (int(value[f].address) - int(value.address)) * 8
                except (gdb.error, TypeError):
                    continue
            inner = f.type.strip_typedefs()
            sub = None
            if rust or virtual(inner):
                try:
                    sub = value[f]
                except gdb.error:
                    continue
            leaves(inner, sub, path + "." + name if name else path, at + where // 8, depth + 1, where % 8, f.bitsize, to)
        return to
    if t.code == gdb.TYPE_CODE_ARRAY or getattr(gdb, "TYPE_CODE_VECTOR", -1) == t.code:
        try:
            lo, hi = t.range()
        except (gdb.error, RuntimeError):
            return to
        of = t.target()
        for i in range(max(0, min(hi - lo + 1, MOST))):
            leaves(of, value[i] if rust and value is not None else None, f"{path}[{i}]", at + i * of.sizeof, depth + 1, 0, 0, to)
        return to
    if t.sizeof:
        names = {str(f.enumval): f.name for f in t.fields()} if t.code == gdb.TYPE_CODE_ENUM else None
        to.append([path, at, t.sizeof, bit, bits, scalar(t), names, t])
    return to


def chosen(t):
    """The case a value of one of Rust's enums is in: gdb gives its type only that one, behind the number that says which."""
    all_ = t.fields() if rust and t.code == gdb.TYPE_CODE_STRUCT else []
    return all_[1] if len(all_) == 2 and all_[0].name is None and all_[0].artificial else None


virtuals = {}


def virtual(t):
    """Whether a class has a virtual base, so that its parts lie where the object says."""
    if t.code != gdb.TYPE_CODE_STRUCT:
        return False
    key = t.name or str(t)
    if key not in virtuals:
        virtuals[key] = False
        virtuals[key] = any(f.is_base_class and getattr(f, "bitpos", None) is None or f.type is not None and f.is_base_class and virtual(f.type.strip_typedefs()) for f in t.fields()) or "virtual " in str(t).split("\n")[0]
    return virtuals[key]


def say(leaf, raw):
    """One leaf in words, from the bytes of the whole."""
    _, at, size, bit, bits, kind, _, t = leaf
    if bits:
        size = (bit + bits + 7) // 8
    b = raw[at : at + size]
    if len(b) < size:
        return "!"
    if kind == "n":
        return "~" if b.count(POISON) == size else "n"
    if bits:
        n = int.from_bytes(b, "little") >> bit & (1 << bits) - 1
        if n == int.from_bytes(bytes([POISON]) * size, "little") >> bit & (1 << bits) - 1 and b.count(POISON) == size:
            return "~"
        return f"i{n - (1 << bits) if kind in 'iE' and n >> bits - 1 else n}"
    if kind == "L" and t.sizeof == 16 and "128" not in t.name:
        b = b[:10]
    if b.count(POISON) == len(b):
        return "~"
    if POISON in b and kind != "x" and (b.count(POISON) > 1 or size == 8):
        return "~" + b.hex()
    if kind in "iE":
        return f"i{int.from_bytes(b, 'little', signed=True)}"
    if kind in "ue":
        return f"i{int.from_bytes(b, 'little')}"
    if kind == "f":
        return "f" + repr(struct.unpack("<" + FLOATS[size], b)[0])
    if kind in "LDc":
        return ("c" if kind == "c" else "L") + gdb.Value(raw[at : at + size], t).format_string()
    return "x" + b.hex()


layouts, contents = {}, {}  # type → its number and leaves;  type, bytes → the content's number


def layout(t, value):
    # What an enum of Rust holds, and so where its parts lie, is another thing for every value.
    changing = virtual(t) or rust
    key = None if changing else (str(t), t.sizeof, t.name)
    if key is None or key not in layouts:
        all_ = leaves(t, value)
        text = json.dumps([x[:7] for x in all_])
        if text not in layouts:
            layouts[text] = (len(layouts), all_)
            put(["t", layouts[text][0], [x[:7] for x in all_]])
        if key is None:
            return layouts[text]
        layouts[key] = layouts[text]
    return layouts[key]


inferior = gdb.selected_inferior()
rust = any(f.endswith(".rs") for f in own_files)


def read(at, n):
    if not n:
        return b""
    try:
        return bytes(inferior.read_memory(at, n))
    except gdb.MemoryError:
        return None


def content(value):
    """The address of a value and the number of what it holds now."""
    t = value.type.strip_typedefs()
    try:
        value.fetch_lazy()
        gone = value.is_optimized_out
    except gdb.error as e:
        return None, plain("o" if "optimized" in str(e) else "!")
    if gone:
        return None, plain("o")
    try:
        at = None if value.address is None else int(value.address)
    except gdb.error:
        at = None
    if t.code in (gdb.TYPE_CODE_REF, gdb.TYPE_CODE_RVALUE_REF):
        at = None  # what gdb calls its address is that of the thing it names
    if t.sizeof > 1 << 20:
        return at, plain("!")
    kind, all_ = layout(t, value)
    try:
        raw = read(at, t.sizeof) if at is not None else bytes(value.bytes)
    except (gdb.error, AttributeError):
        # Some of its parts are known and others are not.
        return at, plain("!")
    if raw is None:
        return at, plain("!")
    key = (kind, raw)
    if key not in contents:
        contents[key] = len(contents)
        put(["v", contents[key], kind, [say(x, raw) for x in all_]])
    return at, contents[key]


def plain(word):
    if word not in contents:
        contents[word] = len(contents)
        put(["v", contents[word], -1, [word]])
    return contents[word]


# ── What the library's own printers say ─────────────────────────────────────


def flat(v, out, depth=0):
    """The simple parts of a value in order, as the printers that come with the library find them."""
    if depth > 8 or len(out) > 400:
        return
    t = v.type.strip_typedefs()
    if t.code in (gdb.TYPE_CODE_REF, gdb.TYPE_CODE_RVALUE_REF):
        return flat(v.referenced_value(), out, depth + 1)
    if re.match(r"alloc::(rc::Rc|sync::Arc)<", t.name or ""):
        return out.append("i%d" % int(v["ptr"]["pointer"]))  # the printer goes on to what it leads to
    if case := chosen(t):
        if case.type.fields():
            return flat(v[case], out, depth + 1)
        return None if case.name == "None" else out.append("=" + case.name)
    p = gdb.default_visualizer(v)
    if re.match(r"std::(any|bitset)\b", t.name or ""):
        raise ValueError("what the printer says of it is not what it holds")
    if p is not None and (hasattr(p, "children") or hasattr(p, "display_hint") and p.display_hint() == "string"):
        if hasattr(p, "children"):
            for _, c in itertools.islice(p.children(), 200):
                flat(c if isinstance(c, gdb.Value) else gdb.Value(c), out, depth + 1)
        else:
            s = p.to_string()
            if getattr(s, "length", 0) > 1 << 20:
                raise ValueError("not built yet")
            s = s.value() if hasattr(s, "value") else s
            out.append("s" + (s if isinstance(s, str) else s.string(errors="replace")))
    elif t.code in (gdb.TYPE_CODE_STRUCT, gdb.TYPE_CODE_UNION):
        for f in t.fields():
            if hasattr(f, "bitpos") and not (f.name or "").startswith("_vptr"):
                flat(v[f], out, depth + 1)
    elif t.code == gdb.TYPE_CODE_ARRAY:
        lo, hi = t.range()
        for i in range(lo, min(hi, lo + 199) + 1):
            flat(v[i], out, depth + 1)
    elif t.code == gdb.TYPE_CODE_FLT:
        out.append("f" + repr(float(v)))
    else:
        out.append("i%d" % int(v))


def leads(v, sp):
    """Where a pointer leads: "p0" to NULL, "p-" to nowhere or below the stack, "p+" to somewhere, and for a string its text."""
    at, to = int(v), v.type.strip_typedefs().target().strip_typedefs()
    if not at:
        return ["p0"]
    if sp - (1 << 22) < at < sp or read(at, 1) is None:
        return ["p-"]
    if to.sizeof != 1 or to.code not in (gdb.TYPE_CODE_INT, gdb.TYPE_CODE_CHAR):
        return ["p+"]
    raw = b""
    while len(raw) < 400 and b"\0" not in raw and (more := read(at + len(raw), 8)):
        raw += more
    return ["p+", raw[:400].split(b"\0")[0].hex()]


def printed(v, sp):
    out = []
    try:
        if v.type.strip_typedefs().code == gdb.TYPE_CODE_PTR:
            return leads(v, sp)
        if v.type.strip_typedefs().code != gdb.TYPE_CODE_STRUCT or gdb.default_visualizer(v) is None:
            return None
        flat(v, out)
    except Exception:  # not built yet: a printer may meet anything
        return None
    return out


# ── Stops ───────────────────────────────────────────────────────────────────

HIDDEN = re.compile(r"__(func__|PRETTY_FUNCTION__|FUNCTION__|for_range|for_begin|for_end|in_chrg|vtt_parm)|.*\\.")
symbols = {}


def variables_of(frame):
    try:
        b = frame.block()
    except RuntimeError:
        return []
    key = (b.start, b.end, str(b.function))
    if key not in symbols:
        found, seen = [], set()
        while b is not None and not b.is_static and not b.is_global:
            mine = []
            for s in b:
                if (s.is_variable or s.is_argument) and not HIDDEN.match(s.name):
                    mine.append((s, s.name in seen))
            seen |= {s.name for s, _ in mine}
            found += mine
            if b.function is not None:
                break
            b = b.superblock
        symbols[key] = found
    out, line, sp = [], frame.find_sal().line, int(gdb.newest_frame().read_register("rsp"))
    for s, hidden in symbols[key]:
        try:
            value = s.value(frame) if s.needs_frame else s.value()
            at, held = content(value)
            # Before its line a variable holds anything, and there are values at which gdb falls over.
            shown = printed(value, sp) if not frame.level() and (s.is_argument or s.line < line) else None
        except gdb.error:
            at, held, shown = None, plain("!"), None
        out.append([s.name, at, held, s.line, int(s.is_argument), int(hidden), shown])
    return out


units, known_globals = set(), []


def globals_of(frame):
    symtab = frame.find_sal().symtab
    if symtab is not None and symtab.objfile is not None and symtab.filename not in units and symtab.fullname() in own_files:
        units.add(symtab.filename)
        for b in (symtab.global_block(), symtab.static_block()):
            for s in b:
                if s.is_variable and s.addr_class in (gdb.SYMBOL_LOC_STATIC, gdb.SYMBOL_LOC_COMPUTED) and not s.name.startswith(("__", "_ZG")) and s.symtab.fullname() in own_files:
                    known_globals.append(s)
    out = []
    for s in known_globals:
        try:
            out.append([s.name, *content(s.value())])
        except gdb.error:
            pass
    return out


def look(called):
    frames, f, top = [], gdb.newest_frame(), None
    while f is not None and len(frames) < DEEPEST:
        own = function_at(f.pc() - (f.level() > 0))
        if own:
            # A call may be the last of its line. What it gave back belongs to that line still.
            line = gdb.find_pc_line(f.pc() - 1).line if called and not f.level() else f.find_sal().line
            frames.append([own[0], line, int(f.type() == gdb.INLINE_FRAME), variables_of(f)])
        try:
            f = f.older()
        except gdb.error:
            break
    return frames


callers = {}


def calls(f):
    if f[0] not in callers:
        code = inferior.architecture().disassemble(f[0], f[1] - 1)
        callers[f[0]] = any(x["asm"].startswith(("call", "bnd call")) for x in code)
    return callers[f[0]]


def main():
    global inferior
    for line in ("startup-with-shell off", "disable-randomization on", "pagination off", "confirm off", "breakpoint always-inserted on", "print thread-events off", "print inferior-events off", "print frame-arguments none", "debuginfod enabled off", "max-value-size unlimited", "print symbol-loading off", "print elements unlimited"):
        gdb.execute("set " + line)
    gdb.execute("handle all nostop noprint pass", to_string=True)
    gdb.execute("unset environment OCSR_JOB")
    gdb.execute("unset environment PYTHONPATH")
    for name in ("LINES", "COLUMNS"):
        if name not in job["env"]:
            gdb.execute("unset environment " + name)
    for name, value in job["env"].items():
        if os.environ.get(name) != value:
            gdb.execute(f"set environment {name} {value}")
    gdb.execute("file " + job["exe"], to_string=True)
    gdb.execute("set args " + job["args"])
    gdb.execute("starti", to_string=True)
    put(["i", inferior.pid])
    out.flush()
    if gdb.newest_frame().pc() != job["entry"]:  # a program without libraries begins there
        gdb.execute("tbreak *%#x" % job["entry"], to_string=True)  # the libraries are in place by then
        gdb.execute("continue", to_string=True)
    if job["child"]:  # a test that runs the program in a process of its own
        gdb.execute("set follow-fork-mode child")
        gdb.execute("tcatch fork", to_string=True)
        gdb.execute("continue", to_string=True)
        gdb.execute("stepi", to_string=True)
        gdb.execute("set follow-fork-mode parent")
        inferior = gdb.selected_inferior()
    for at in sorted(points | after):
        b = gdb.Breakpoint("*%#x" % at, internal=True)
        b.silent, b.thread = True, gdb.selected_thread().global_num  # two threads at once, and gdb loses a stop
    lows, last, stops = {f[0]: f[2] for f in functions}, None, 0
    while stops < job["limit"]:
        gdb.execute("continue", to_string=True)
        if not inferior.pid or gdb.selected_thread() is None:
            break
        frame = gdb.newest_frame()
        pc = frame.pc()
        if gdb.selected_thread().num != 1 or pc not in points and pc not in after:
            continue
        older, own = frame, function_at(pc)
        while older.type() == gdb.INLINE_FRAME:
            older = older.older()
        older = older.older()
        top = (int(older.read_register("rsp")) if older else 0, own[0])
        # After a call the recorder stops only when the call led through lines of the program's own.
        if pc not in points and top == last:
            continue
        last = top
        # Below the stack pointer nothing is in use, except by a function that calls no other.
        if pc in lows or calls(own):
            sp = int(frame.read_register("rsp"))
            for at in range(sp - lows[own[0]], sp, 4096):
                try:
                    inferior.write_memory(at, bytes([POISON]) * min(4096, sp - at))
                except gdb.MemoryError:
                    pass
        put(["s", pc, look(pc not in points), globals_of(frame), int(frame.read_register("rsp"))])
        if stops < len(ask):
            put(["m", [(read(at, n) or b"").hex() for at, n in ask[stops]]])
        stops += 1
        try:
            gdb.newest_frame().select()
        except gdb.error:
            break


why = "ended"
try:
    main()
except Exception:
    why = traceback.format_exc()
put(["e", why])
out.close()
try:
    if inferior.pid:
        gdb.execute("kill")
except gdb.error:
    pass
gdb.execute("quit")
