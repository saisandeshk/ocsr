# Read by gdb while a crashed program still stands: the calls, what each was given, and what on the line was null or out
# of range. Writes JSON to $OCSR_WHERE. See guard.c.
import json, os, re, time
import gdb

FRAMES = 40                                 # innermost calls to describe; the outermost one is always kept
CHAIN = re.compile(r"(\*\s*)?([A-Za-z_]\w*)((?:\s*(?:->|\.)\s*[A-Za-z_]\w*|\s*\[\s*\w+\s*\])*)")
STEP = re.compile(r"\s*(?:(->|\.)\s*([A-Za-z_]\w*)|\[\s*(\w+)\s*\])")


def text(value):
    try:
        s = " ".join(value.format_string(max_elements=24, max_depth=2, repeat_threshold=6).split())
    except Exception:
        return "?"
    return s if len(s) <= 120 else s[:117] + "..."


def is_null(value):
    return value.type.strip_typedefs().code == gdb.TYPE_CODE_PTR and int(value) == 0


def values(frame):
    out, seen = [], set()
    try:
        block = frame.block()
    except RuntimeError:
        return out
    line = frame.find_sal().line
    while block and len(out) < 24:
        for s in block:
            if not (s.is_argument or s.is_variable) or s.name in seen or block.is_global or block.is_static:
                continue
            seen.add(s.name)
            v = {"name": s.name, "arg": s.is_argument, "later": not s.is_argument and s.line >= line}
            try:
                value = s.value(frame)
                v["text"], v["null"] = text(value), is_null(value)
            except Exception:
                v["text"] = "?"
            out.append(v)
        if block.function:
            break
        block = block.superblock
    return out


def clues(frame, line):
    """Pointers on the line that are null (those it goes through first), and indexes outside their array."""
    through, plain, outside = [], [], []
    frame.select()
    line = re.sub(r'"(?:\\.|[^"\\])*"|//.*', '""', line)
    for star, name, rest in CHAIN.findall(line):
        expr, steps = name, list(STEP.finditer(rest))
        try:
            value = gdb.parse_and_eval(expr)
            for m in steps:
                op, field, index = m.groups()
                if (op == "->" or index) and is_null(value):
                    through.append(expr)
                    break
                kind = value.type.strip_typedefs()
                if index and kind.code == gdb.TYPE_CODE_ARRAY:
                    i, (low, high) = int(gdb.parse_and_eval(index)), kind.range()
                    if high >= low and not low <= i <= high:
                        outside.append({"expr": f"{expr}[{index}]", "name": index, "index": i, "length": high + 1})
                expr += f"[{index}]" if index else op + field
                value = gdb.parse_and_eval(expr)
            else:
                if is_null(value):
                    (through if star else plain).append(expr)
        except Exception:
            continue
    return through or plain, outside


def divisor(frame, line):
    """What an integer was divided by, when the line divides once by something simple."""
    found = re.findall(r"[/%]=?\s*([A-Za-z_][\w.]*(?:->\w+)*)", re.sub(r'"(?:\\.|[^"\\])*"|//.*|/\*.*?\*/', '""', line))
    for expr in found:
        try:
            value = int(gdb.parse_and_eval(expr))
        except Exception:
            continue
        if value == 0 or len(found) == 1:
            return {"expr": expr, "value": str(value)}
    return None


def main():
    lwp, home = int(os.environ.get("OCSR_LWP", "0")), os.environ.get("OCSR_DIR", "")
    for t in gdb.selected_inferior().threads():
        if t.ptid[1] == lwp:
            t.switch()
    frame, frames, depth, more, until = gdb.newest_frame(), [], 0, False, time.monotonic() + 0.35
    out = {"sp": int(frame.read_register("sp")), "nulls": [], "outside": [], "thread": lwp != gdb.selected_inferior().pid}
    try:
        out["insn"] = frame.architecture().disassemble(frame.pc())[0]["asm"]
    except Exception:
        pass
    mine = None
    while frame is not None:
        older = frame.older()
        if depth < FRAMES or older is None:
            sal = frame.find_sal()
            file = sal.symtab.fullname() if sal.symtab else None
            own = bool(file and home and file.startswith(home + "/"))
            if own and mine is None:
                mine = (frame, file, sal.line)
            frames.append({"name": frame.name() or "??", "file": file, "line": sal.line if file else 0, "depth": depth, "values": values(frame) if own and depth < 12 else []})
        frame, depth = older, depth + 1
        if depth % 256 == 0 and time.monotonic() > until:
            more = True
            break
    if mine:
        try:
            with open(mine[1], errors="replace") as f:
                line = f.read().split("\n")[mine[2] - 1]
            out["nulls"], out["outside"] = clues(mine[0], line)
            out["divisor"] = divisor(mine[0], line)
        except (OSError, IndexError, gdb.error):
            pass
    end = None
    with open(f"/proc/{gdb.selected_inferior().pid}/maps") as f:
        for l in f:
            if "[stack]" in l:
                end = int(l.split("-")[0], 16)
    return {**out, "frames": frames, "depth": depth, "more": more, "stackEnd": end}


try:
    result = main()
except Exception as e:
    result = {"frames": [], "depth": 0, "error": str(e)}
with open(os.environ["OCSR_WHERE"], "w") as f:
    json.dump(result, f)
gdb.execute("kill")
