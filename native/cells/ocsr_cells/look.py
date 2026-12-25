# Looking into the session: its names and what they hold, and tables a page at a time. Nothing here may be slow or change
# anything: it is asked after every cell.
import itertools
import reprlib
import types

MOST = 500  # names
WIDE = 200  # columns


def kind(value):
    """What a value is for the table view: "frame" (pandas), "polars", "array" (numpy, torch, jax) or None."""
    t = type(value)
    top = (t.__module__ or "").partition(".")[0]
    if top == "pandas" and t.__name__ in ("DataFrame", "Series"):
        return "frame"
    if top == "polars" and t.__name__ in ("DataFrame", "Series"):
        return "polars"
    if t.__name__ in ("ndarray", "Tensor", "Parameter", "ArrayImpl", "matrix") and hasattr(value, "shape"):
        return "array"
    return None


def times(shape):
    return " × ".join(f"{n:,}" for n in shape)


def shape(value):
    """ "150 × 4" when it can be opened as a table."""
    k = kind(value)
    if k in ("frame", "polars"):
        return times(value.shape)
    if k == "array" and len(value.shape) and all(value.shape):
        return times(value.shape)
    return None


short = reprlib.Repr()
short.maxstring = short.maxother = 100
short.maxlist = short.maxtuple = short.maxset = short.maxdict = 8


def one(name, value):
    t = type(value)
    out = {"name": name, "type": t.__name__}
    k = kind(value)
    if k:
        out["size"] = times(value.shape)
        dtype = getattr(value, "dtype", None)
        device = str(getattr(value, "device", "") or "")
        out["value"] = " ".join(filter(None, [str(dtype or "").replace("torch.", ""), device if device not in ("", "cpu") else ""]))
        if k != "array":
            columns = getattr(value, "columns", None)
            out["value"] = ", ".join(map(str, itertools.islice(columns, 12))) if columns is not None else str(dtype)
        elif not value.shape:
            out["value"] = short.repr(value.item()) if hasattr(value, "item") else str(value)[:100]
        if shape(value):
            out["table"] = True
        return out
    if callable(getattr(value, "parameters", None)) and callable(getattr(value, "state_dict", None)):  # a network of torch
        n = sum(p.numel() for p in value.parameters())
        out["size"] = f"{n:,} parameters"
        return out
    if isinstance(value, (str, bytes, list, tuple, set, frozenset, dict)):
        out["size"] = f"{len(value):,}"
    if t.__module__ == "builtins" or t.__repr__ is not object.__repr__:
        # The repr of something unknown may be long or slow: only that of plain things and of what is short.
        out["value"] = short.repr(value)[:200]
    return out


HIDDEN = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type)


def names(space):
    out = []
    for name, value in list(space.items()):
        if name[0] == "_" or name in ("In", "Out") or isinstance(value, HIDDEN):
            continue
        if type(value).__module__ in ("typing", "__future__"):
            continue
        try:
            out.append(one(name, value))
        except Exception:
            out.append({"name": name, "type": type(value).__name__})
        if len(out) == MOST:
            break
    return out


def said(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    text = v if isinstance(v, str) else str(v)
    return text if len(text) <= 400 else text[:400] + "…"


def page(value, start, count):
    """Rows [start, start + count) as text."""
    k = kind(value)
    if k == "polars" and not hasattr(value, "columns"):
        value = value.to_frame()
    if k == "frame":
        if not hasattr(value, "columns"):
            value = value.to_frame()
        total, wide = value.shape
        some = value.iloc[start : start + count, :WIDE]
        columns = [{"name": said(c), "number": getattr(t, "kind", "O") in "iufc"} for c, t in zip(some.columns, some.dtypes)]
        cells = [[said(v) for v in some.iloc[:, i].tolist()] for i in range(some.shape[1])]
        index = [said(i) for i in some.index.tolist()]
    elif k == "polars":
        total, wide = value.shape
        some = value[:, :WIDE].slice(start, count)
        columns = [{"name": c, "number": t.is_numeric()} for c, t in some.schema.items()]
        cells = [["null" if v is None else said(v) for v in some[c].to_list()] for c in some.columns]
        index = [str(start + i) for i in range(some.height)]
    else:
        dims = tuple(value.shape)
        rows = dims[:-1] if len(dims) > 1 else dims
        total = 1
        for n in rows:
            total *= n
        wide = dims[-1] if len(dims) > 1 else 1
        # An array of more than two sides is laid out matrix below matrix.
        value = value.reshape(total, wide)[start : start + count, :WIDE]
        if hasattr(value, "detach"):
            value = value.detach().cpu()
        some = value.tolist()
        columns = [{"name": str(i), "number": not some or isinstance(some[0][i], (int, float, complex))} for i in range(min(wide, WIDE))]
        cells = [[said(row[i]) for row in some] for i in range(len(columns))]
        index = [", ".join(map(str, places(start + i, rows))) for i in range(len(some))]
    return {
        "columns": columns,
        "rows": [list(r) for r in zip(*cells)] if cells else [[] for _ in index],
        "index": index,
        "from": start,
        "total": total,
        **({"wide": wide} if wide > WIDE else {}),
    }


def places(i, dims):
    out = []
    for n in reversed(dims):
        out.append(i % n)
        i //= n
    return out[::-1]
