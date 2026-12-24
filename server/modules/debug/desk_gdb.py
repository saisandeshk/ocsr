# Runs inside gdb, on top of its own debug adapter (gdb -i=dap -x desk_gdb.py). The adapter carries the messages;
# the requests here answer in one go what a reader wants to see at a stop: threads and who holds which lock, frames,
# values with what is unfolded, registers, machine code and memory. Reading never runs the program's code, is always
# bounded (an uninitialized std::vector claims billions of items), and a value that cannot be read says so.
import itertools
import os
import re
import resource
import struct

import gdb
from gdb.dap import events as dap_events
from gdb.dap import frames, globalvars, scopes, varref
from gdb.dap.breakpoint import suppress_new_breakpoint_event
from gdb.dap.server import request, send_event

for setting in ("confirm off", "pagination off", "width 0", "height 0", "debuginfod enabled off", "print object on", "print static-members off", "print thread-events off",
                "print null-stop on", "print max-depth 4", "print frame-arguments all", "startup-with-shell on", "breakpoint pending on", "can-use-hw-watchpoints 1", "disassembly-flavor intel", "python print-stack none", "max-value-size 1048576"):
    try:
        gdb.execute("set " + setting, to_string=True)
    except gdb.error:
        pass  # an older gdb without this setting

# Only what would end the program stops it; the rest is the program's own business unless a signal is asked for.
FATAL = ("SIGSEGV", "SIGBUS", "SIGFPE", "SIGILL", "SIGABRT", "SIGSYS")
gdb.execute("handle all nostop noprint pass", to_string=True)
gdb.execute("handle %s stop print pass" % " ".join(FATAL), to_string=True)

resource.setrlimit(resource.RLIMIT_CORE, (1, resource.getrlimit(resource.RLIMIT_CORE)[1]))  # 1 means: a crash leaves no core dump, and no wait for one

# Resuming happens once per test of a condition. The adapter's own listeners would send a message each time.
for owner, name in ((dap_events, "_cont"), (varref, "clear_vars"), (scopes, "clear_scopes"), (frames, "_clear_frame_ids"), (globalvars, "clear")):
    try:
        gdb.events.cont.disconnect(getattr(owner, name))
    except (AttributeError, gdb.error, RuntimeError, ValueError):
        pass
for event, name in (("stop", "_on_stop"), ("inferior_call", "_on_inferior_call")):
    try:
        getattr(gdb.events, event).disconnect(getattr(dap_events, name))
    except (AttributeError, gdb.error, RuntimeError, ValueError):
        pass

PAGE = 100          # children shown before "more"
home = ""           # the workspace: code below it is the reader's own
sources = []        # the files the program was built from
last = {}           # why the program stopped
returned = None     # (function, value) after stepping out
values = {}         # id → gdb.Value, for setting; good until the program moves
leaving = ""        # the function a step out is leaving
then = None         # what to do once a library function has returned
in_call = False


def refuse(message):
    raise gdb.dap.startup.DAPException(message)


# ── Running ───────────────────────────────────────────────────────────────

@gdb.events.cont.connect
def on_resume(event):
    dap_events.inferior_running = True


def forget():
    global returned
    returned = None
    values.clear()


@gdb.events.inferior_call.connect
def on_call(event):
    global in_call
    in_call = isinstance(event, gdb.InferiorCallPreEvent)
    if not in_call:
        dap_events.inferior_running = False


@gdb.events.stop.connect
def on_stop(event):
    global last, returned
    dap_events.inferior_running = False
    if in_call and not isinstance(event, (gdb.SignalEvent, gdb.BreakpointEvent)):
        return
    global then
    details, after = dict(getattr(event, "details", None) or {}), then
    then = None
    if after and details.get("reason") == "function-finished":
        return gdb.post_event(lambda: begin(after))
    last = {"reason": details.get("reason", "stopped"), "thread": gdb.selected_thread().global_num}
    if isinstance(event, gdb.BreakpointEvent):
        last["points"] = [ours[b.number] for b in event.breakpoints if b.number in ours]
        if "reason" not in details:  # the function of a watched variable returned: gdb has only words for it
            last["reason"] = "watchpoint-scope"
        for b in event.breakpoints:
            if b.type == gdb.BP_CATCHPOINT and b.number in ours:
                last.update(caught=True, **thrown())
    if "signal-name" in details:
        last["signal"] = details["signal-name"]
        if details["signal-name"] in ("SIGSEGV", "SIGBUS"):
            try:
                last["address"] = hex(int(gdb.parse_and_eval("$_siginfo._sifields._sigfault.si_addr")))
            except (gdb.error, gdb.MemoryError):
                pass
    if "value" in details and isinstance(details["value"], dict):
        last.update(old=details["value"].get("old"), new=details["value"].get("new"))
    if "finish-value" in details:
        returned = (leaving, details["finish-value"])
    send_event("desk.stopped", last)


@gdb.events.exited.connect
def on_exit(event):
    dap_events.inferior_running = False
    signal = gdb.convenience_variable("_exitsignal")
    name = None
    if not hasattr(event, "exit_code") and signal is not None:
        name = signal_name(int(signal))
    send_event("desk.ended", {"code": getattr(event, "exit_code", None), "signal": name})


def signal_name(number):
    import signal
    try:
        return signal.Signals(number).name
    except ValueError:
        return "signal %d" % number


def thrown():
    """The C++ exception being thrown or caught. libstdc++ has no debug information on most machines, so its type and
    message are read the way the C++ runtime itself finds them: from the type_info given to the probe."""
    out, chain, memory = {}, [], gdb.selected_inferior()
    word = lambda at: int.from_bytes(memory.read_memory(at, 8).tobytes(), "little")
    text = lambda at: gdb.Value(at).cast(gdb.lookup_type("char").pointer()).string(errors="replace")
    try:
        where, info = int(gdb.parse_and_eval("$_probe_arg0")), int(gdb.parse_and_eval("$_probe_arg1"))
        while info and len(chain) < 20:
            chain.append(text(word(info + 8)).lstrip("*"))
            single = "__si_class_type_info" in gdb.execute("info symbol %d" % word(info), to_string=True)
            info = word(info + 16) if single else 0
        out["exception"] = gdb.execute("demangle -l c++ -- _ZTI" + chain[0], to_string=True).strip().replace("typeinfo for ", "")
        if "St11logic_error" in chain or "St13runtime_error" in chain:
            out["message"] = text(word(where + 8))  # both keep it right after the vtable
        else:
            out["message"] = plain(gdb.Value(where).cast(gdb.lookup_type(out["exception"]).pointer()).dereference())
    except FAILS:
        pass
    return out


@request("desk.run")
def run(*, args: str = "", cwd: str, env=None, tty: str, first: bool = False, mine: str = "", files=(), **rest):
    global home, sources
    home, sources = mine.rstrip("/") + "/", files
    inferior = gdb.selected_inferior()
    gdb.execute("cd " + cwd, to_string=True)
    gdb.execute("set inferior-tty " + tty, to_string=True)
    inferior.arguments = args  # as typed: the shell splits it, and it may redirect
    if env:
        inferior.clear_env()
        for name, value in env.items():
            inferior.set_env(name, value)
    skip_libraries(True)
    if any(re.search(r"\.(s|S|asm)$", f) and "intel_syntax" not in open(f, errors="replace").read() for f in files):
        gdb.execute("set disassembly-flavor att")  # the way the reader writes it
    if first:
        return begin("start &")
    begin("run &")


def begin(command):
    forget()
    try:
        gdb.execute(command, from_tty=False, to_string=True)
    except gdb.error as e:
        refuse(str(e))
    dap_events.inferior_running = True


skips = []


def skip_libraries(on):
    """Stepping into push_back should not land in the middle of libstdc++."""
    global skips
    if on and not skips:
        for root in ("/usr/include", "/usr/lib/gcc", "/rustc", os.path.expanduser("~/.rustup"), os.path.expanduser("~/.cargo/registry"), "/build"):
            for depth in range(1, 13):  # a * does not cross a /
                gdb.execute("skip -gfi " + root + "/*" * depth, to_string=True)
        skips = [line.split()[0] for line in gdb.execute("info skip", to_string=True).splitlines() if line[:1].isdigit()]
    elif not on and skips:
        gdb.execute("skip delete " + " ".join(skips), to_string=True)
        skips = []


@request("desk.library")
def library(*, on: bool, **rest):
    skip_libraries(not on)


def select(thread=None, level=None):
    if thread is not None:
        for t in gdb.selected_inferior().threads():
            if t.global_num == thread:
                t.switch()
                break
        else:
            refuse("That thread has ended.")
    frame = gdb.newest_frame()
    for _ in range(level or 0):
        if frame.older() is None:
            break
        frame = frame.older()
    frame.select()
    return frame


@request("desk.go")
def go(*, how: str, thread=None, instruction: bool = False, **rest):
    """A step is a step in the reader's own code: from inside a library function it first runs that to its end."""
    global leaving, then
    command = {"continue": "continue &", "over": "nexti &" if instruction else "next &", "into": "stepi &" if instruction else "step &", "out": "finish &"}[how]
    then = None
    if how != "continue":
        frame, above = select(thread), None
        while not instruction and frame is not None and not is_mine(place(frame)[0]):
            frame, above = frame.older(), frame
        if above is None or frame is None:
            frame = gdb.newest_frame()
        elif how != "out":
            frame, command, then = above, "finish &", command
        frame.select()
        leaving = short(frame.name())
        if command == "finish &" and frame.older() is None:
            refuse("This is the outermost function. Continue runs it to its end.")
    begin(command)


@request("desk.pause", expect_stopped=False)
def pause(**rest):
    gdb.execute("interrupt -a", to_string=True)


@request("desk.jump")
def jump(*, path: str, line: int, thread=None, **rest):
    frame = select(thread)
    function = frame.function()
    if function is None:
        refuse("The program is not in your code here.")
    block = frame.block()
    while block.function is None:
        block = block.superblock
    places = [e.pc for e in frame.find_sal().symtab.linetable() if e.line == line and block.start <= e.pc < block.end]
    if not places or os.path.realpath(frame.find_sal().symtab.fullname()) != os.path.realpath(path):
        refuse("Only a line of %s can come next." % short(function.name))
    gdb.execute("set var $pc = %d" % min(places), to_string=True)
    forget()
    last.clear()
    last.update(reason="jump", thread=gdb.selected_thread().global_num)


# ── Breakpoints ───────────────────────────────────────────────────────────

points = {}   # our id → (what was asked, gdb.Breakpoint)
ours = {}     # gdb's number → our id


class Picky(gdb.Breakpoint):
    """Breakpoints gdb cannot express: a message instead of a stop, every tenth time, exactly the third time."""

    def ask(self, point):
        self.point, self.seen = point, 0
        self.parts = re.split(r"\{([^{}]*)\}", point.get("log") or "")
        self.test = re.fullmatch(r"\s*(==|>=|>|%)?\s*(\d+)\s*", point.get("hits") or "")
        return self

    def stop(self):
        condition = self.point.get("if")
        if condition:
            try:
                if not bool(gdb.parse_and_eval(condition)):
                    return False
            except (gdb.error, gdb.MemoryError):
                return False
        self.seen += 1
        if self.test:
            n, kind = int(self.test[2]), self.test[1]
            if kind == "%" and self.seen % max(1, n) or kind == "==" and self.seen != n or kind == ">" and self.seen <= n or kind in (None, ">=") and self.seen < n:
                return False
        if not self.point.get("log"):
            return True
        text = ""
        for i, part in enumerate(self.parts):
            if i % 2:
                try:
                    part = plain(gdb.parse_and_eval(part))
                except (gdb.error, gdb.MemoryError) as e:
                    part = "<%s>" % e
            text += part
        send_event("desk.log", {"id": self.point["id"], "text": text})
        return False


def make(p):
    kind = p["kind"]
    if kind == "exception":
        before = {b.number for b in gdb.breakpoints()}
        gdb.execute("catch " + p["name"], to_string=True)
        return next(b for b in gdb.breakpoints() if b.number not in before)
    if kind == "panic":  # its name depends on the version of Rust
        for name in ("std::panicking::rust_panic", "rust_panic", "__rustc::rust_panic"):
            b = gdb.Breakpoint(function=name)
            if not b.pending:
                return b
            b.delete()
        refuse("This program has no panics to stop at.")
    if kind == "data":
        spec = p["expr"] if p.get("lasting") or on_this_frame(p["expr"]) else "-location " + p["expr"]
        return gdb.Breakpoint(spec, type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_ACCESS if p.get("reads") else gdb.WP_WRITE)
    where = {"line": lambda: dict(source=p["path"], line=p["line"]), "function": lambda: dict(function=p["name"]), "address": lambda: dict(spec="*" + p["name"])}[kind]()
    if p.get("log") or p.get("hits"):
        return Picky(**where).ask(p)
    return gdb.Breakpoint(**where)


def on_this_frame(expr):
    """A local variable is gone when its function returns, and gdb notices only if it is watched by name."""
    if not gdb.selected_inferior().pid:
        return False
    frame, place = gdb.selected_frame(), gdb.parse_and_eval(expr).address
    return place is not None and frame.older() is not None and int(frame.read_register("sp")) - 128 <= int(place) < int(frame.older().read_register("sp"))


def about(p, b):
    out = {"id": p["id"], "ok": True, "hits": getattr(b, "seen", b.hit_count)}
    if p["kind"] in ("line", "function"):
        spots = [l for l in b.locations if l.source]
        if b.pending or not spots:
            out.update(ok=False, why="There is no code of the program on this line." if p["kind"] == "line" else "The program has no function called %s." % p["name"])
        else:
            near = min(spots, key=lambda l: abs(l.source[1] - p.get("line", 0)))
            out.update(line=near.source[1], path=near.fullname or near.source[0])
    return out


@request("desk.breakpoints", expect_stopped=False)
def breakpoints(*, list, thread=None, frame=None, **rest):
    """The whole list each time. What did not change is left alone, so hit counts survive."""
    wanted, out = {p["id"]: p for p in list}, []
    with suppress_new_breakpoint_event():
        for id, (asked, b) in [*points.items()]:
            if id not in wanted or {**asked, "kind": ""} != {**wanted[id], "kind": ""}:
                if b.is_valid():
                    ours.pop(b.number, None)
                    b.delete()
                del points[id]
        for id, p in wanted.items():
            if id in points and points[id][1].is_valid():
                out.append(about(p, points[id][1]))
                continue
            b = None
            try:
                if p["kind"] == "data" and thread is not None and not p.get("lasting"):
                    select(thread, frame)
                b = make(p)
                if p.get("if") and not isinstance(b, Picky):
                    b.condition = p["if"]
                points[id], ours[b.number] = (p, b), id
                out.append(about(p, b))
            except (*FAILS, gdb.dap.startup.DAPException) as e:
                if b is not None and b.is_valid():
                    b.delete()
                out.append({"id": id, "ok": False, "why": sentence(e)})
    return {"list": out}


@request("desk.signals", expect_stopped=False)
def signals(*, stop, **rest):
    gdb.execute("handle all nostop noprint pass", to_string=True)
    gdb.execute("handle %s stop print pass" % " ".join({*FATAL, *stop}), to_string=True)


def sentence(e):
    text = str(e).strip().rstrip(".")
    return text[:1].upper() + text[1:] + "."


# ── Values ────────────────────────────────────────────────────────────────

LIMITS = dict(max_elements=16, max_depth=2, repeat_threshold=12, styling=False, static_members=False)
NEW = int(re.match(r"\d+", gdb.VERSION)[0]) >= 14
CHARS = ("char", "unsigned char", "signed char", "char8_t", "char16_t", "char32_t", "wchar_t")
FAILS = (gdb.error, gdb.MemoryError, RuntimeError, ValueError, OverflowError, UnicodeError, StopIteration, TypeError, KeyError, AttributeError)


def brief(v, format=None, depth=2, **limits):
    """A value in a few words. Structs are written here, so that inherited members read as members and vtables stay out."""
    t = v.type.strip_typedefs()
    known = None if format else of_threads(v)
    if known:
        return known
    if t.code == gdb.TYPE_CODE_ARRAY and depth and (t.target().strip_typedefs().code == gdb.TYPE_CODE_STRUCT or str(t.target()) in ("pthread_t", *LOCKS)) and gdb.selected_frame().language() != "rust":
        low, high = t.range()
        parts = [brief(v[i], format, depth - 1, **limits) for i in range(low, min(high, low + 7) + 1)]
        return "{" + ", ".join(parts) + (", …" if high - low > 7 else "") + "}"
    if t.code in (gdb.TYPE_CODE_STRUCT, gdb.TYPE_CODE_UNION) and depth and v.is_optimized_out is False and gdb.default_visualizer(v) is None and not is_rust_enum(v):
        parts = ["%s%s" % (name + " = " if not name.isdigit() else "", brief(seen_as(part, False), format, depth - 1)) for name, part, _ in itertools.islice(fields(v, "", "."), 9)]
        text = ", ".join(parts[:8]) + (", …" if len(parts) > 8 else "")
        return "(%s)" % text if parts and " = " not in parts[0][:40] and gdb.selected_frame().language() == "rust" else "{%s}" % text
    text = v.format_string(**{**LIMITS, **limits}, **({"format": format} if format else {}))
    text = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    text = re.sub(r"std::[\w:]+(?:<[^=]*?>)? (?:of length|with) 0(?: elements?)?(?:, capacity \d+)?(?! elements)", "{}", text) if "std::" in text and not SIZED.match(text) else text
    text = NESTED.sub("", text) if not SIZED.match(text) else text[:4] + NESTED.sub("", text[4:])
    if t.code == gdb.TYPE_CODE_PTR and text == "0x0":
        return null_name()
    return tidy(text, t)


def tidy(text, t):
    """Numbers and names as people write them, leaving what is inside quotes alone."""
    while t.code == gdb.TYPE_CODE_ARRAY:
        t = t.target().strip_typedefs()
    single = t.code == gdb.TYPE_CODE_FLT and t.sizeof == 4
    rust, out = gdb.selected_frame().language() == "rust", re.split(r'("(?:[^"\\]|\\.)*")', text)
    for i in range(0, len(out), 2):
        part = re.sub(r"0x[0-9a-f]+ $", "", out[i]) if i + 1 < len(out) else out[i]  # "one" needs no address before it
        part = re.sub(r"-?\d+\.\d+(?:e[+-]\d+)?", lambda m: number(m[0], single), part)
        if rust and "::" in part:
            while re.search(r"<[^<>]*>", part):
                part = re.sub(r"<[^<>]*>", "", part)
            part = re.sub(r"\b(?:\w+::)+(?=\w)", "", part)
        out[i] = part.replace("...", "…")
    return "".join(out)


def number(text, single):
    """0.1, not 0.10000000000000001: the shortest text that is the same number."""
    value = float(text)
    if single:
        same = struct.pack("f", value)
        return next((short for short in ("%.*g" % (n, value) for n in range(1, 10)) if struct.pack("f", float(short)) == same), text)
    return repr(value) if len(text) > 15 else text


NESTED = re.compile(r"std::[\w:]+(?:<[^=]*?>)? (?:of length|with) \d+(?: elements?)?(?:, capacity \d+)? = |_vptr\.\w+ = 0x[0-9a-f]+ <[^>]*>(?:, )?")


def null_name():
    return {"c": "NULL", "c++": "nullptr", "rust": "null"}.get(gdb.selected_frame().language(), "0x0")


def is_rust_enum(v):
    try:
        return gdb.selected_frame().language() == "rust" and any(f.artificial or f.name is None for f in v.type.strip_typedefs().fields())
    except FAILS:
        return False


def plain(v):
    """For messages: a string without its quotes and address."""
    t = v.type.strip_typedefs()
    try:
        if t.code in (gdb.TYPE_CODE_PTR, gdb.TYPE_CODE_ARRAY) and str(t.target().strip_typedefs().unqualified()) in CHARS:
            return v.string(errors="replace", length=-1)
    except FAILS:
        pass
    text = brief(v)
    return text[1:-1] if len(text) > 1 and text[0] == text[-1] == '"' else text


def is_text(t):
    return t.code in (gdb.TYPE_CODE_PTR, gdb.TYPE_CODE_ARRAY) and str(t.target().strip_typedefs().unqualified()) in CHARS and t.target().sizeof == 1


def join(expr, more, arrow=False):
    """p->next, box.side, grid[1][2]: the way someone would type it."""
    if not expr:
        return ""
    if not re.fullmatch(r"[\w.\[\]:>$-]+", expr):
        expr = "(%s)" % expr
    return expr + more


def seen_as(v, real_class=True):
    """What to look at: through references, and as the class the object really is."""
    t = v.type.strip_typedefs()
    if t.code in (gdb.TYPE_CODE_REF, gdb.TYPE_CODE_RVALUE_REF):
        v = v.referenced_value()
        t = v.type.strip_typedefs()
    if not real_class:
        return v
    try:
        if t.code == gdb.TYPE_CODE_PTR and t.target().strip_typedefs().code == gdb.TYPE_CODE_STRUCT and int(v):
            real = v.dynamic_type
            if str(real) != str(v.type):
                v = v.cast(real)
        elif t.code == gdb.TYPE_CODE_STRUCT and v.address is not None:
            real = v.dynamic_type
            if str(real) != str(v.type):
                v = v.cast(real)
    except FAILS:
        pass
    return v


# "std::vector of length 3, capacity 4 = {3, 1, 2}" reads better as "{3, 1, 2}" with "3 items" beside it.
SIZED = re.compile(r"^(?:std::[\w:]+|[A-Z]\w*)(?:<.*?>)? ?(?:of length|with|\(size=|\(len: ?)\s*(\d+)(?: elements?|\))?(?:, capacity \d+|, cap: \d+\))?\)?(?: = )?(.*)$")


def printed(v, printer, format):
    """A value with a pretty-printer: its text, a note, and whether it can be unfolded."""
    out, name = {}, str(v.type.strip_typedefs().unqualified())
    hint = printer.display_hint() if hasattr(printer, "display_hint") else None
    text = brief(v, format)
    if hint == "string":
        return {"text": text}
    if re.match(r"std::(unique_ptr|shared_ptr|weak_ptr)\b", name):
        inner = next(iter(printer.children()), None) if hasattr(printer, "children") else None
        uses = re.search(r"use count (\d+)", text)
        if inner is None:
            return {"text": "nullptr"}
        out = shown(inner[1], None, "")
        if uses:
            out["note"] = uses[1] + (" owner" if uses[1] == "1" else " owners")
        out["through"] = inner[1]
        return out
    held = re.match(r"std::(optional|variant|any)\b", name)
    if held:
        if "[no contained value]" in text or "[valueless" in text:
            return {"text": "nothing", "quiet": True}
        inside = re.search(r"=\s*\{(.*)\}$", text)
        out["text"] = re.sub(r"^\[[^\]]*\] = ", "", inside[1]) if inside else text
        out["kids"] = 1
        return out
    m = SIZED.match(text)
    if m:
        count = int(m[1])
        rest = re.sub(r"\[\d+\] = ", "", m[2]) if re.match(r"std::(__\w+::)?(unordered_)?(multi)?set\b", name) else m[2]
        out.update(text=rest or "{}", note="empty" if not count else "%s item%s" % (format_count(count), "" if count == 1 else "s"), kids=count)
        return out
    out["text"] = re.sub(r"^std::[\w:]+(<.*?>)? = ", "", text)
    if hasattr(printer, "children"):
        out["kids"] = sum(1 for _ in itertools.islice(printer.children(), PAGE + 1))
    return out


LOCKS = ("pthread_mutex_t", "std::mutex", "std::recursive_mutex", "std::timed_mutex", "std::recursive_timed_mutex")


def of_threads(v):
    """A lock says who holds it, and a pthread_t which thread it is."""
    name = str(v.type.unqualified())
    if name not in LOCKS and name != "pthread_t":
        return None
    everyone = gdb.selected_inferior().threads()
    if name == "pthread_t":
        handle = int(v).to_bytes(8, "little")
        return next(("thread %d" % t.global_num for t in everyone if t.is_valid() and t.handle() == handle), hex(int(v)))
    if v.address is None:
        return None
    held, _, owner = struct.unpack("<iIi", gdb.selected_inferior().read_memory(int(v.address), 12))
    return "unlocked" if not held else "locked by " + next(("thread %d" % t.global_num for t in everyone if t.ptid[1] == owner), "a thread that ended")


def format_count(n):
    return "{:,}".format(n)


def shown(v, format, expr):
    """How one value looks on one line."""
    if v.is_optimized_out:
        return {"text": "optimized out", "remark": True}
    v = seen_as(v)
    t = v.type.strip_typedefs()
    printer = gdb.default_visualizer(v)
    if printer is not None and not (format and t.code != gdb.TYPE_CODE_STRUCT):
        try:
            return printed(v, printer, format)
        except FAILS as e:
            return {"text": "not set up yet, or damaged", "remark": True, "why": sentence(e)}
    known = of_threads(v)
    if known:
        return {"text": known, **({"kids": 1} if t.code != gdb.TYPE_CODE_INT else {})}
    if t.code == gdb.TYPE_CODE_PTR:
        address, target = int(v), t.target().strip_typedefs()
        out = {"to": hex(address)}
        if format:
            return {**out, "text": v.format_string(format=format, styling=False)}
        if address == 0:
            return {"text": null_name(), "null": True}
        if target.code == gdb.TYPE_CODE_FUNC:
            name = re.search(r"<([^+>]+)", brief(v))
            return {**out, "text": name[1] if name else hex(address), "note": "function"}
        if is_text(t):
            try:
                v.dereference().fetch_lazy()
                return {**out, "text": re.sub(r"^<[^>]*> ", "", brief(v, max_elements=200)), "kids": 1}
            except FAILS:
                return {**out, "text": hex(address), "note": "nothing can be read there", "bad": True}
        name = re.search(r"<([^>]+)>", brief(v))
        out["text"] = name[1] if name and not name[1].startswith("_") else hex(address)
        if target.code == gdb.TYPE_CODE_VOID or target.sizeof == 0:
            return out
        try:
            inside = v.dereference()
            inside.fetch_lazy()
            out.update(peek=brief(seen_as(inside), depth=1, max_elements=8, max_depth=1), kids=1)
        except FAILS:
            out.update(note="nothing can be read there", bad=True)
        return out
    raw = t.code == gdb.TYPE_CODE_ARRAY and str(t.target().strip_typedefs().unqualified()) == "unsigned char"
    out = {"text": brief(v, format or ("x" if raw else None), **({"max_elements": 200} if is_text(t) else {}))}
    if t.code == gdb.TYPE_CODE_ARRAY:
        low, high = t.range()
        out["kids"] = max(0, high - low + 1)
    elif t.code in (gdb.TYPE_CODE_STRUCT, gdb.TYPE_CODE_UNION):
        out["kids"] = len(t.fields())
        if t.code == gdb.TYPE_CODE_UNION:
            out["note"] = "union"
    elif t.code in (gdb.TYPE_CODE_FUNC, gdb.TYPE_CODE_METHOD):
        out["text"] = re.sub(r"^\{.*?\} 0x[0-9a-f]+ ", "", out["text"])
    return out


def children(v, expr, look):
    """(name, value, expression) of what is inside, lazily."""
    many = look.get("as")
    v = seen_as(v)
    t = v.type.strip_typedefs()
    if many and t.code in (gdb.TYPE_CODE_PTR, gdb.TYPE_CODE_ARRAY):
        count = int(gdb.parse_and_eval(str(many)))
        if not 0 <= count <= 10_000_000:
            raise ValueError("%s is %s, which is not a length." % (many, format_count(count)))
        start = v if t.code == gdb.TYPE_CODE_PTR else v[t.range()[0]].address
        for i in range(count):
            yield "[%d]" % i, (start + i).dereference(), join(expr, "[%d]" % i)
        return
    printer = gdb.default_visualizer(v)
    if printer is not None and hasattr(printer, "children"):
        if re.match(r"std::(unique_ptr|shared_ptr|weak_ptr)\b", str(t.unqualified())):
            inner = next(iter(printer.children()), None)
            if inner is not None:
                yield from children(inner[1], typed(inner[1]), {})
            return
        if hasattr(printer, "display_hint") and printer.display_hint() == "map":
            pairs = iter(printer.children())
            for _, key in pairs:
                _, value = next(pairs)
                yield "[%s]" % (plain_key(key)), as_value(value), typed(value)
            return
        for name, value in printer.children():
            value = as_value(value)
            yield str(name), value, typed(value)
        return
    if t.code == gdb.TYPE_CODE_PTR:
        target = t.target().strip_typedefs()
        inside = v.dereference()
        if is_text(t):
            for i in itertools.count():
                byte = (v + i).dereference()
                yield "[%d]" % i, byte, join(expr, "[%d]" % i)
                if int(byte) == 0:
                    return
        elif target.code in (gdb.TYPE_CODE_STRUCT, gdb.TYPE_CODE_UNION) and gdb.default_visualizer(inside) is None:
            yield from fields(inside, expr, "->")
        else:
            yield "*" + (expr if re.fullmatch(r"\w+", expr or "") else ""), inside, "*" + expr if expr else ""
    elif t.code == gdb.TYPE_CODE_ARRAY:
        low, high = t.range()
        for i in range(low, high + 1):
            yield "[%d]" % i, v[i], join(expr, "[%d]" % i)
    else:
        yield from fields(v, expr, ".")


def fields(v, expr, dot):
    if is_rust_enum(v):
        for f in v.type.strip_typedefs().fields():
            if f.name and not f.artificial and hasattr(f, "bitpos") and f.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
                yield from fields(v[f], "", ".")
        return
    for f in v.type.strip_typedefs().fields():
        if not hasattr(f, "bitpos") and not f.is_base_class:
            continue  # a static member belongs to the class, not to this value
        if f.is_base_class or not f.name:
            yield from fields(v[f], expr, dot)  # a base class, an anonymous struct or union: its members are ours
        elif f.name.startswith("_vptr"):
            continue
        else:
            name = f.name[2:] if re.fullmatch(r"__\d+", f.name) else f.name  # the parts of a Rust tuple
            yield name, v[f], join(expr, dot + name)


def as_value(v):
    return v if isinstance(v, gdb.Value) else gdb.Value(v)


def plain_key(key):
    key = as_value(key)
    return brief(key, max_elements=40)


def typed(v):
    try:
        where, name = v.address and hex(int(v.address)), str(v.type.unqualified())
        return "" if not where else "*(%s as *mut %s)" % (where, name) if gdb.selected_frame().language() == "rust" else "{%s} %s" % (name, where)
    except FAILS:
        return ""


# Template arguments nobody wrote: allocators, comparisons, hashes, deleters.
IMPLIED = re.compile(r",\s*(?:std::)?(?:allocator|less|hash|equal_to|default_delete|char_traits|alloc::alloc::Global|deque)\s*(?=<|,|>|$)")


def type_name(t):
    text = str(t)
    if "<" not in text:
        return text.replace("::__cxx11", "")
    text = re.sub(r"std::(__cxx11::)?basic_string<char, std::char_traits<char>, std::allocator<char>\s*>", "std::string", text).replace("::__cxx11", "")
    while True:
        m = IMPLIED.search(text)
        if not m:
            break
        end, deep = m.end(), 0
        while end < len(text) and (deep or text[end] not in ",>"):
            deep += {"<": 1, ">": -1}.get(text[end], 0)
            end += 1
        text = text[:m.start()] + text[end:]
    text = re.sub(r"\s+>", ">", text)
    return re.sub(r"\b(?:alloc|core|std)::(?:\w+::)+(?=[A-Z])", "", text)


def describe(id, name, v, expr, views):
    """One row of the tree, and the rows under it when it is unfolded."""
    look = views.get(id) or {}
    row = {"id": id, "name": name}
    try:
        values[id] = v
        row["type"] = type_name(v.type)
        out = shown(v, look.get("format"), expr)
        out.pop("through", None)
        row.update(out)
        if expr:
            row["expr"] = expr
        if v.address is not None:
            row.update(at=hex(int(v.address)), size=v.type.sizeof)
        if look.get("as") and "to" in row or look.get("as") and row.get("kids"):
            row["kids"] = 1
        if look.get("open") and row.get("kids") and not row.get("remark"):
            row.update(inside(id, v, expr, look, views))
    except FAILS as e:
        row.update(text=row.get("text") or "cannot be read", remark="text" not in row, why=sentence(e))
    return row


def inside(id, v, expr, look, views):
    limit, rows, used = look.get("count") or PAGE, [], {}
    try:
        for name, value, path in itertools.islice(children(v, expr, look), limit + 1):
            if len(rows) == limit:
                return {"inside": rows, "more": True}
            used[name] = used.get(name, 0) + 1
            key = name if used[name] == 1 else "%s #%d" % (name, used[name])
            rows.append(describe(id + "/" + key.replace("/", "|"), key, value, path, views))
    except FAILS as e:
        if not rows or not isinstance(e, StopIteration):
            rows.append({"id": id + "/!", "name": "", "text": sentence(e), "remark": True})
    return {"inside": rows}


# ── Frames and what they hold ─────────────────────────────────────────────

def is_mine(path):
    return bool(path) and home != "/" and path.startswith(home)


def short(name):
    """std::vector<int, std::allocator<int> >::push_back(int&&) → std::vector::push_back"""
    if not name:
        return "??"
    if not name.startswith("operator"):
        while "<" in name.replace("operator<", "") and re.search(r"<[^<>]*>", name):
            name = re.sub(r"<[^<>]*>", "", name)
    name = re.sub(r"\(.*\)( const)?$", "", name) if not name.startswith("(") else name
    name = re.sub(r"^(__GI_+|_IO_)(?=\w)", "", name)  # what glibc calls its own puts
    name = re.sub(r"^__(\w+?)_(avx|evex|sse|ssse|erms|generic)\w*$", r"\1", name)  # strlen, whichever version this processor got
    return name.replace("::{{closure}}", "::{closure}")


def place(frame):
    sal = frame.find_sal()
    if sal.symtab is None:
        return None, None
    return sal.symtab.fullname(), sal.line


def frame_row(frame, level, args=True):
    path, line = place(frame)
    row = {"level": level, "name": short(frame.name()), "mine": is_mine(path), "pc": hex(frame.pc())}
    if row["mine"] and frame.language() == "rust":
        row["name"] = row["name"].partition("::")[2] or row["name"]  # every name in a crate starts with the crate
    if path and line:
        row.update(path=path, line=line)
    else:
        library = gdb.current_progspace().solib_name(frame.pc())
        if library:
            row["library"] = os.path.basename(library)
    if frame.function() is not None and row["mine"]:
        row["from"] = frame.function().line
        if args:
            row["args"] = arguments(frame)
    return row


def arguments(frame):
    out = []
    for block in blocks(frame):
        for sym in block:
            if sym.is_argument:
                try:
                    v = sym.value(frame)
                    text = "optimized out" if v.is_optimized_out else brief(seen_as(v), depth=1, max_elements=6, max_depth=1, **({"max_characters": 30} if NEW else {}))
                except FAILS:
                    text = "?"
                out.append([sym.name, text if len(text) < 40 else text[:38] + "…"])
    return out


def blocks(frame):
    """The scopes around the current line, innermost first, up to the function."""
    try:
        block = frame.block()
    except RuntimeError:
        return
    while block is not None and not block.is_global and not block.is_static:
        yield block
        if block.function is not None:
            return
        block = block.superblock


def too_early(sym, frame, table):
    """C shows a variable before its line has run, with whatever was in memory. Say so instead."""
    path, line = place(frame)
    if not line or not sym.line or sym.line < line:
        return False
    if sym.addr_class == gdb.SYMBOL_LOC_STATIC:
        return False
    if sym.line > line:
        return True
    # On its own line it is set once the first stretch of that line is behind us (a for loop comes back to it).
    pc, start = frame.pc(), None
    for entry in table:
        if start is None:
            if entry.line == sym.line:
                start = entry.pc
        elif entry.line != sym.line:
            return start <= pc < entry.pc or pc < start
    return False


texts = {}


def source_line(path, line):
    if path not in texts:
        try:
            with open(path, encoding="utf8", errors="replace") as f:
                texts[path] = f.read().split("\n")
        except (OSError, TypeError):
            texts[path] = []
    return texts[path][line - 1] if 0 < line <= len(texts[path]) else ""


def line_table(frame):
    sal, function = frame.find_sal(), None
    for block in blocks(frame):
        function = block
    if sal.symtab is None or function is None or function.function is None:
        return []
    return sorted((e for e in sal.symtab.linetable() if function.start <= e.pc < function.end), key=lambda e: e.pc)


def locals_of(frame, views, prefix):
    args, rows, used = [], [], set()
    c_like = frame.language() in ("c", "c++")
    table = line_table(frame) if c_like else []
    for block in blocks(frame):
        here = []
        for sym in block:
            if not (sym.is_variable or sym.is_argument) or sym.is_artificial and sym.name != "this":
                continue
            if sym.name == "iter" and frame.language() == "rust" and re.match(r"\s*(?:'\w+:\s*)?for\b", source_line(place(frame)[0], sym.line)):
                continue  # the iterator behind a for loop, which nobody wrote
            hidden = sym.name in used
            used.add(sym.name)
            name = sym.name if not hidden else sym.name + " (outer)"
            id = "%s/%s" % (prefix, name)
            if c_like and not sym.is_argument and too_early(sym, frame, table):
                here.append({"id": id, "name": name, "text": "not set yet", "type": type_name(sym.type), "remark": True, "line": sym.line})
                continue
            try:
                value = sym.value(frame) if sym.needs_frame else sym.value()
            except FAILS as e:
                here.append({"id": id, "name": name, "text": "cannot be read", "type": type_name(sym.type), "remark": True, "why": sentence(e)})
                continue
            row = describe(id, name, value, "" if hidden else sym.name, views)
            if sym.line:
                row["line"] = sym.line
            (args if sym.is_argument else here).append(row)
        rows = here + rows
    return args + rows


known_globals = None


def globals_list():
    """Every variable outside functions in the files the program was built from."""
    global known_globals
    if known_globals is None:
        known_globals = []
        for path in sources:
            try:
                gdb.execute('list "%s":1,1' % path, to_string=True)  # the one way to a file's table that needs no line with code
                table = gdb.decode_line()[1][0].symtab
                for block in (table.static_block(), table.global_block()):
                    known_globals += [(path, sym.line, sym.name) for sym in block if sym.is_variable and not sym.is_artificial and "::{" not in sym.name]
            except (*FAILS, IndexError):
                pass
    return known_globals


def global_value(path, name):
    symbol = None
    try:
        symbol = gdb.lookup_static_symbol(name) or gdb.lookup_global_symbol(name)
        if symbol is not None and symbol.symtab.fullname() == path and not symbol.needs_frame:
            return symbol.value()
    except FAILS:
        pass
    return gdb.parse_and_eval("'%s'::%s" % (path, name))


def globals_of(path, views):
    rows, several = [], len({p for p, _, _ in globals_list()}) > 1
    ordered = sorted(globals_list(), key=lambda g: (g[0] != path, g[0], g[1]))
    names = [name for _, _, name in ordered]
    for file, line, name in ordered[:300]:
        label = name if names.count(name) == 1 else "%s (%s)" % (name, os.path.basename(file))
        id = "globals/" + label
        try:
            row = describe(id, label, global_value(file, name), name, views)
        except FAILS as e:
            row = {"id": id, "name": label, "text": "cannot be read", "remark": True, "why": sentence(e)}
        if several and file != path:
            row["file"] = os.path.basename(file)
        rows.append(row)
    return rows


def registers_of(frame):
    rows = []
    for r in frame.architecture().registers("general"):
        if re.fullmatch(r"[c-gs]s|[fg]s_base|k\d|gs_base", r.name):
            continue  # segments and masks: never what a program for people is about
        try:
            v = frame.read_register(r)
            v.fetch_lazy()
            row = {"id": "registers/" + r.name, "name": r.name, "type": str(v.type), "text": brief(v), "expr": "$" + r.name}
            values[row["id"]] = v
            if v.type.sizeof == 8 and v.type.code != gdb.TYPE_CODE_FLAGS:
                bits = int(v) & (1 << 64) - 1
                symbol = re.search(r"<[^>]+>", v.format_string(symbols=True))
                row.update(text=hex(bits), to=hex(bits), note=symbol[0][1:-1] if symbol else str(bits - (1 << 64) if bits >> 63 else bits) if 9 < bits < 1 << 40 or bits >> 40 == (1 << 24) - 1 else "")
            rows.append(row)
        except FAILS:
            continue
    return rows


def code_of(frame):
    """The machine code around the program counter: the whole function when it has a sensible size."""
    pc, arch, start, stop, name = frame.pc(), frame.architecture(), None, None, None
    for block in blocks(frame):
        if block.function is not None:
            start, stop, name = block.start, block.end, block.function.name
    if start is None:
        symbol = re.match(r"(\S+)(?: \+ (\d+))? in section", gdb.execute("info symbol %d" % pc, to_string=True))
        start, name = pc - int(symbol[2] or 0) if symbol else pc, symbol[1] if symbol else None
    if pc - start > 6000 or stop is not None and stop - start > 24000:
        start, stop = pc, None
    rows = arch.disassemble(start, stop - 1) if stop else arch.disassemble(start, count=max(80, (pc - start) // 2 + 60))
    out = []
    for r in rows:
        sal = gdb.find_pc_line(r["addr"])
        out.append({"at": hex(r["addr"]), "by": r["addr"] - start, "text": re.sub(r"\s+", " ", r["asm"]), **({"line": sal.line} if sal.symtab and sal.line else {})})
    return {"name": short(name) if name else None, "pc": hex(pc), "path": place(frame)[0], "rows": out[:2000]}


# ── Threads, and who waits for whom ───────────────────────────────────────

WAITS = (("join", r"join"), ("condition", r"cond_|condvar|Condvar"), ("semaphore", r"sem_|semaphore"), ("barrier", r"barrier"), ("lock", r"mutex|lll_lock|rwlock|Mutex|RwLock"), ("input", r"^(__GI_)?(__libc_)?read$|_IO_new_file_underflow"))


def waiting(thread, threads):
    """What a thread is blocked on. glibc keeps the owner's id inside a mutex, and the thread to join in its own record;
    the address is still in the register the futex call was made with."""
    frame, names = gdb.newest_frame(), []
    while frame is not None and len(names) < 12:
        names.append(frame.name() or "")
        if is_mine(place(frame)[0]):
            break
        frame = frame.older()
    kind = next((k for k, pattern in WAITS if any(re.search(pattern, n) for n in names[:-1])), None)
    if kind is None:
        return None
    out = {"kind": kind}
    try:
        if int(gdb.parse_and_eval("$orig_rax")) != 202:
            return out if kind != "lock" else None
        word = int(gdb.newest_frame().read_register("rdi"))
        memory = gdb.selected_inferior()
        if kind == "lock":
            out.update(what=lock_name(word, frame), at=hex(word))
            owner = int.from_bytes(memory.read_memory(word + 8, 4).tobytes(), "little")
        elif kind == "join":
            owner = int.from_bytes(memory.read_memory(word, 4).tobytes(), "little")
        else:
            return out
        for t in threads:
            if t.ptid[1] == owner:
                out["by"] = t.global_num
    except FAILS:
        pass
    return out


def lock_name(address, frame):
    for path, _, name in globals_list():
        try:
            v = global_value(path, name)
            start = int(v.address)
            if start <= address < start + v.type.sizeof:
                return name + dig(v.type.strip_typedefs(), address - start)
        except FAILS:
            continue
    # On the heap or a stack: the words the reader used for it on that line.
    if frame is not None:
        text = source_line(*place(frame))
        m = re.search(r"lock\w*\s*\(\s*&?\s*([^;]+?)\s*\)\s*(?:;|$|[!=)])", text) or re.search(r"([\w.>-]+)(?:\.|->)lock\(", text)
        if m:
            return m[1]
    return "the lock at " + hex(address)


def dig(t, offset):
    if re.search(r"mutex|rwlock", str(t)) and t.code != gdb.TYPE_CODE_ARRAY or t.code not in (gdb.TYPE_CODE_ARRAY, gdb.TYPE_CODE_STRUCT):
        return ""
    if t.code == gdb.TYPE_CODE_ARRAY:
        item = t.target()
        return "[%d]" % (offset // item.sizeof) + dig(item.strip_typedefs() if not item.name or "mutex" not in item.name else item, offset % item.sizeof)
    for f in t.fields():
        if hasattr(f, "bitpos") and f.bitpos // 8 <= offset < f.bitpos // 8 + f.type.sizeof:
            return "." + f.name + (dig(f.type if "mutex" in str(f.type) else f.type.strip_typedefs(), offset - f.bitpos // 8)) if f.name else ""
    return ""


def threads_of():
    everyone, out = sorted(gdb.selected_inferior().threads(), key=lambda t: t.num), []
    current = gdb.selected_thread()
    for t in everyone[:200]:
        row = {"id": t.global_num, "name": t.name or "thread", "main": t.ptid[0] == t.ptid[1]}
        try:
            t.switch()
            frame, level = gdb.newest_frame(), 0
            row["top"] = short(frame.name())
            while frame is not None and level < 40 and not is_mine(place(frame)[0]):
                frame, level = frame.older(), level + 1
            if frame is not None and is_mine(place(frame)[0]):
                path, line = place(frame)
                row.update(name=t.name or "thread", where=short(frame.name()), path=path, line=line)
            if len(everyone) > 1:
                wait = waiting(t, everyone)
                if wait:
                    row["waits"] = wait
        except FAILS:
            pass
        out.append(row)
    if current is not None and current.is_valid():
        current.switch()
    return out, knot(out)


def knot(threads):
    """A circle of threads, each waiting for a lock the next one holds."""
    holds = {t["id"]: t["waits"]["by"] for t in threads if t.get("waits", {}).get("kind") == "lock" and "by" in t["waits"]}
    for start in holds:
        path, at = [], start
        while at in holds and at not in path:
            path.append(at)
            at = holds[at]
        if at in path:
            return path[path.index(at):]
    return None


# ── The one question ──────────────────────────────────────────────────────

@request("desk.look")
def look(*, thread=None, frame=None, views=None, watches=(), registers: bool = False, code: bool = False, globals: bool = False, depth: int = 40, threads: bool = True, **rest):
    """Everything a stop shows. `frame` left out means: the reader's own code nearest to where the program stopped.
    `views` says what is unfolded, by function; "*" is for every one of them."""
    views, out = views or {}, {"why": last, "language": "c"}
    values.clear()
    if threads:
        out["threads"], out["knot"] = threads_of()
    newest = select(thread if thread is not None else last.get("thread"))
    out["thread"] = gdb.selected_thread().global_num
    rows, f = [], newest
    while f is not None and len(rows) < depth:
        rows.append(frame_row(f, len(rows)))
        try:
            f = f.older()
        except gdb.error:
            break  # the stack itself is damaged
    while len(rows) > 1 and f is None and rows[-1]["name"] == "??" and "library" not in rows[-1]:
        rows.pop()  # an assembly program has nothing below its start
    out.update(frames=rows, deeper=f is not None)
    if frame is None:
        frame = next((r["level"] for r in rows if r["mine"]), 0)
    chosen = select(None, frame)
    views = {**views.get("*", {}), **views.get(rows[frame]["name"] if frame < len(rows) else "", {})}
    out.update(frame=frame, key=str(chosen).split(",")[0] + str(chosen.name()), language=chosen.language(), locals=locals_of(chosen, views, "locals"))
    if returned is not None and returned[1] is not None:
        out["returned"] = describe("returned/value", returned[0], returned[1], "", views)
    path = place(chosen)[0]
    out["watches"] = [watch(w, views) for w in watches]
    out["globals"] = globals_of(path, views) if globals else len(globals_list())
    if registers:
        out["registers"] = registers_of(chosen)
    if code:
        out["code"] = code_of(chosen)
    out["points"] = [about(p, b) for p, b in points.values() if b.is_valid()]
    return out


def watch(expr, views):
    id = "watches/" + expr
    try:
        return describe(id, expr, quietly(expr), expr, views)
    except FAILS as e:
        return {"id": id, "name": expr, "text": sentence(e), "remark": True, "expr": expr}


def quietly(expr):
    """Evaluate without letting the expression change anything."""
    with gdb.with_parameter("may-call-functions", "off"), gdb.with_parameter("may-write-memory", "off"), gdb.with_parameter("may-write-registers", "off"):
        v = gdb.parse_and_eval(expr)
        if v.type.code != gdb.TYPE_CODE_VOID:
            v.fetch_lazy()
        return v


@request("desk.hover")
def hover(*, expr: str, thread=None, frame=None, views=None, **rest):
    select(thread, frame)
    try:
        return describe("hover/" + expr, expr, quietly(expr), expr, views or {})
    except FAILS as e:
        refuse(sentence(e))


@request("desk.set")
def assign(*, id: str, value: str, thread=None, frame=None, **rest):
    select(thread, frame)
    if id not in values:
        refuse("That value has moved on.")
    target = seen_as(values[id])
    try:
        target.assign(gdb.parse_and_eval(value))
    except FAILS as e:
        refuse(sentence(e))


@request("desk.console", defer_events=False)
def console(*, text: str, thread=None, frame=None, views=None, id: str, **rest):
    """An expression, or else a gdb command."""
    select(thread, frame)
    problem = None
    if not re.match(r"\s*(x/|p/|print/|info\s|set\s+var\s)", text):
        try:
            v = gdb.parse_and_eval(text)
            if v.type.strip_typedefs().code == gdb.TYPE_CODE_VOID:
                return {"text": ""}
            v.fetch_lazy()
            return {"value": describe(id, text, v, "", views or {})}
        except FAILS as e:
            problem = e
    word = re.match(r"\s*([\w-]*)", text)[1]
    if problem is not None and word:
        try:
            gdb.execute("help " + word, to_string=True)
        except gdb.error:
            refuse(sentence(problem))
    if re.fullmatch(r"q|qu|qui|quit|exit", word):
        refuse("Stop ends the program. The debugger stays.")
    try:
        gdb.execute("frame", to_string=True)  # "list" and "info line" start from here
        return {"text": gdb.execute(text, from_tty=False, to_string=True)}
    except gdb.error as e:
        refuse(sentence(problem if problem is not None and re.match(r"No symbol", str(problem)) and "ndefined" in str(e) else e))


def parts(t, base=0, name="", deep=0, out=None):
    """Which bytes are which: [name, offset, size] of every field and element. What no part covers is padding."""
    out = [] if out is None else out
    t = t.strip_typedefs()
    if len(out) >= 256 or not t.sizeof:
        return out
    if t.code == gdb.TYPE_CODE_STRUCT and deep < 4:
        for f in t.fields():
            if hasattr(f, "bitpos") and not f.bitsize:  # not the static ones, and not single bits
                parts(f.type, base + f.bitpos // 8, name if f.is_base_class or not f.name else (name + "." if name else "") + f.name, deep + 1, out)
    elif t.code == gdb.TYPE_CODE_ARRAY and t.target().strip_typedefs().sizeof > 1 and deep < 4:
        low, high = t.range()
        for i in range(low, min(high, low + 255) + 1):
            parts(t.target(), base + (i - low) * t.target().sizeof, "%s[%d]" % (name, i), deep + 1, out)
    else:
        out.append([name, base, t.sizeof])
    return out


@request("desk.memory")
def memory(*, at: str, offset: int = 0, count: int, thread=None, frame=None, **rest):
    """Bytes around an address. What cannot be read comes back as gaps, not as an error."""
    select(thread, frame)
    try:
        v = quietly(at)
        t = v.type.strip_typedefs()
        if t.code == gdb.TYPE_CODE_PTR or v.address is None:
            kind = t.target() if t.code == gdb.TYPE_CODE_PTR else None
            base, size = int(v), kind.sizeof if kind else 1
        else:
            kind, base, size = t, int(v.address), t.sizeof
        known = parts(kind) if kind else []
    except FAILS as e:
        refuse(sentence(e))
    start, inferior, out = max(0, base + offset), gdb.selected_inferior(), []
    at, end = start, start + min(count, 65536)
    while at < end:
        stop = min(end, (at | 4095) + 1)
        try:
            out.append(inferior.read_memory(at, stop - at).tobytes().hex())
        except FAILS:
            out.append("--" * (stop - at))
        at = stop
    return {"base": hex(base), "size": size, "start": hex(start), "bytes": "".join(out), "parts": known if len(known) > 1 or known and known[0][0] else []}


@request("desk.pid", expect_stopped=False)
def pid(**rest):
    return {"pid": gdb.selected_inferior().pid}
