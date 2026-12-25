# What went wrong, as facts: the desk draws it. The last thing first, then what it came from.
import itertools
import linecache
import os
import re
import sys
import traceback

OURS = os.path.dirname(os.path.abspath(__file__))
CELL = re.compile(r"^<cell (\d+)>$")
LONG = 20_000
MANY = 60


class Say(Exception):
    """Something to tell in a sentence. Where it happened is of no interest."""


def cut(text, most=LONG):
    return text if len(text) <= most else f"{text[:most]}… ({len(text) - most:,} more characters)"


def positions(code, at):
    if at < 0 or not hasattr(code, "co_positions"):
        return None, None, None
    line, end, a, b = next(itertools.islice(code.co_positions(), at // 2, None), (None,) * 4)
    return end if end != line else line, a, b


def columns(text, a, b):
    """Python counts bytes, the editor letters."""
    raw = text.encode("utf-8", "replace")
    return len(raw[:a].decode("utf-8", "replace")), len(raw[:b].decode("utf-8", "replace"))


def call(frame, line, at, root):
    code = frame.f_code
    file = code.co_filename
    name = getattr(code, "co_qualname", code.co_name).replace("<locals>.", "")
    out = {"name": name, "line": line}
    text = linecache.getline(file, line, frame.f_globals).rstrip("\n") if line else ""
    if text:
        out["text"] = text[:400]
        end, a, b = positions(code, at)
        if a is not None and b is not None:
            if end != line:
                b = len(text.encode())
            a, b = columns(text, a, b)
            # What is marked is of use only when it is less than the whole line.
            if text[a:b].strip() != text.strip():
                out["from"], out["to"] = a, b
    cell = CELL.match(file)
    if cell:
        out["cell"] = int(cell[1])
        out["own"] = True
    elif not file.startswith("<") and os.path.exists(file):
        full = os.path.abspath(file)
        inside = os.path.relpath(full, root) if full.startswith(root + os.sep) else None
        out["path"] = inside or full
        if inside and not re.search(r"(^|/)(site-packages|\.?venv|node_modules)/", inside):
            out["own"] = True
    else:
        out["path"] = file  # made while running, or compiled: "pandas/_libs/index.pyx" is not on this machine
    return out


def same(a, b):
    return a.get("line") == b.get("line") and a.get("path") == b.get("path") and a.get("cell") == b.get("cell")


def shorter(calls):
    """A function that calls itself a thousand times is told once, with how often."""
    out = []
    i = 0
    while i < len(calls):
        for size in (1, 2, 3):
            n = 1
            while i + (n + 1) * size <= len(calls) and all(
                same(calls[i + k], calls[i + n * size + k]) for k in range(size)
            ):
                n += 1
            if n > 3:
                out += calls[i : i + size]
                out[-1] = {**out[-1], "again": n - 1}
                i += n * size
                break
        else:
            out.append(calls[i])
            i += 1
    if len(out) > MANY:
        middle = len(out) - MANY
        out = out[: MANY // 2] + [{**out[MANY // 2], "skipped": middle}] + out[-MANY // 2 + 1 :]
    return out


def one(e, root):
    kind = type(e)
    if isinstance(e, Say):
        return {"name": "", "text": str(e), "calls": []}
    calls = []
    # A cell's own beginning is no call, and ours are nobody's business.
    tb = e.__traceback__
    while tb:
        if not tb.tb_frame.f_code.co_filename.startswith(OURS):
            calls.append(call(tb.tb_frame, tb.tb_lineno, tb.tb_lasti, root))
        tb = tb.tb_next
    out = {"name": kind.__name__, "calls": shorter(calls)}
    if isinstance(e, SyntaxError) and e.filename:
        text = (e.text or linecache.getline(e.filename, e.lineno or 0)).rstrip("\n")
        a = max(0, (e.offset or 1) - 1)
        b = getattr(e, "end_offset", None) or 0
        b = b - 1 if b - 1 > a and getattr(e, "end_lineno", e.lineno) == e.lineno else a + 1
        cell = CELL.match(e.filename)
        where = {"cell": int(cell[1])} if cell else {"path": e.filename}
        out["calls"].append(
            {"name": "", "line": e.lineno or 1, "text": text[:400], "from": a, "to": b, "own": True, **where}
        )
        out["text"] = e.msg or ""
        return out
    try:
        said = "".join(traceback.TracebackException(kind, e, e.__traceback__, compact=True).format_exception_only())
        said = re.sub(r"\x1b\[[\d;]*m", "", said).rstrip("\n")
        _, colon, text = said.partition(": ")
        out["text"] = cut(text if colon else "")
    except Exception:
        out["text"] = f"(the message itself could not be made: str() of {kind.__name__} failed)"
    # "sklearn.cross_validation" is not missing: sklearn is there, and has no such part any more.
    if isinstance(e, ModuleNotFoundError) and e.name and "." not in e.name:
        out["missing"] = e.name
    return out


def tell(e, root):
    """The exception, its causes, and the parts of a group."""
    out = []
    seen = set()
    link = None
    while e is not None and id(e) not in seen and len(out) < 12:
        seen.add(id(e))
        w = one(e, root)
        if link:
            w["link"] = link
        # A library that catches its own error and says it again has said it.
        again = link and (w["name"], w["text"]) == (out[-1]["name"], out[-1]["text"])
        if not again or any(c.get("own") for c in w["calls"]):
            out.append(w)
        for part in getattr(e, "exceptions", ())[:10] if isinstance(e, groups) else ():
            if isinstance(part, BaseException):
                out.append({**one(part, root), "link": "part"})
        if e.__cause__ is not None:
            e, link = e.__cause__, "cause"
        elif e.__context__ is not None and not e.__suppress_context__:
            e, link = e.__context__, "during"
        else:
            break
    return out


groups = getattr(sys.modules["builtins"], "BaseExceptionGroup", ())
