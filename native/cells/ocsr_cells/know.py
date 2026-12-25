# What the session knows of the names in its code while somebody writes: what may follow one, what it is now, how it is called.
#
# Asking must change nothing and take no time. So nothing of the owner's is run, and of a library only what is named here: no
# calls, no properties, no __getattr__, no __repr__, no __eq__. An expression is read as a tree (`find`); each step of it is
# looked up where Python keeps it, in the dictionaries of objects and classes (`attribute`), or taken from a kind of value that is
# known to hand out its parts without any work (`item`). Everything else is Unknown, and then the text alone has to do.
import ast
import builtins
import enum
import inspect
import itertools
import json
import keyword
import linecache
import os
import re
import sys
import time
import types

MOST = 1000  # things in one list
SOON = 0.06  # seconds; what has been found by then is all there is
LONG = 0.25  # seconds, for keys, which nobody else can name: whoever writes sees no other list meanwhile
LARGE = 1_000_000  # numbers that are looked through for the smallest and the largest


class Unknown(Exception):
    """It could only be said by running something."""


class Like:
    """Nobody has worked this value out, but it has the columns of that one: `df[df.age > 30]`, `df.head()`."""

    def __init__(self, value):
        self.value = value.value if type(value) is Like else value


ANY = object()  # something between brackets that was not worked out: `df.age > 30`


# ── Where Python keeps things ────────────────────────────────────────────────

line_of = type.__dict__["__mro__"].__get__  # the classes a class is made of
dict_of = type.__dict__["__dict__"].__get__
name_of = type.__dict__["__name__"].__get__
home_of = type.__dict__["__module__"].__get__
space_of = types.ModuleType.__dict__["__dict__"].__get__

NONE = object()
FUNCTIONS = (types.FunctionType, types.BuiltinFunctionType, types.MethodDescriptorType, types.WrapperDescriptorType, types.ClassMethodDescriptorType)
METHODS = (types.MethodType, types.MethodWrapperType)
# Functions of a class that a library has made for them.
MADE = ("ufunc", "_ArrayFunctionDispatcher", "cython_function_or_method", "fused_cython_function", "_lru_cache_wrapper", "partial")
PLAIN = (str, int, float, complex, bool, bytes, type(None))
# Libraries whose attributes written in C are a look at what is there.
OPEN = ("builtins", "numpy", "torch", "pandas", "collections", "functools", "datetime", "decimal", "types")
# Properties of pandas and polars that are no work.
LOOKS = {"loc", "iloc", "at", "iat", "columns", "index", "dtypes", "dtype", "shape", "size", "ndim", "name", "schema", "height", "width", "obj"}
# What gives a table with the same columns.
SAME = {"head", "tail", "sample", "copy", "sort_values", "sort_index", "query", "dropna", "fillna", "drop_duplicates", "nlargest", "nsmallest", "round", "ffill", "bfill", "groupby", "filter", "sort", "limit", "with_columns", "clone", "lazy", "collect", "group_by"}  # fmt: skip


def top(t):
    """The library a class is from."""
    home = home_of(t)
    return home.partition(".")[0] if type(home) is str else ""


def static(t, name):
    """What a class has under a name, and which of its classes has it."""
    for c in line_of(t):
        space = dict_of(c)
        if name in space:
            return space[name], c
    return NONE, None


def own(v):
    """What stands in the object itself."""
    t = type(v)
    if isclass(t, types.ModuleType):
        return space_of(v)
    raw, _ = static(t, "__dict__")
    space = raw.__get__(v, t) if type(raw) in (types.GetSetDescriptorType, types.MemberDescriptorType) else None
    return space if isclass(type(space), dict) else {}


def isclass(t, c):
    return c in line_of(t)


def kind(v):
    """What it is, for those that are looked into in a way of their own."""
    t = type(v)
    if t in PLAIN:
        return "plain"
    name, home = name_of(t), top(t)
    if home in ("pandas", "geopandas"):
        if any(name_of(c) == "Index" for c in line_of(t)):
            return "index"
        return {"DataFrame": "frame", "GeoDataFrame": "frame", "Series": "series", "GeoSeries": "series", "_LocIndexer": "loc", "_iLocIndexer": "iloc", "DataFrameGroupBy": "group"}.get(name)  # fmt: skip
    if home == "polars":
        return {"DataFrame": "polars", "LazyFrame": "lazy", "Series": "column"}.get(name)
    if home == "torch" and name in ("Tensor", "Parameter"):
        return "tensor"
    for c in line_of(t):
        if c is dict:
            return "dict"
        if home_of(c) == "numpy":
            if name_of(c) == "ndarray":
                return "array"
            if name_of(c) == "generic" and home == "numpy":
                return "scalar"
        if name_of(c) == "Module" and home_of(c) == "torch.nn.modules.module":
            return "network"
        if c is types.ModuleType:
            return "module"
        if c is type:
            return "class"
    if t in FUNCTIONS or t in METHODS or name in MADE and home in ("numpy", "functools", ""):  # Cython's hides where it is from
        return "function"
    return None


def parts(net):
    """The parameters, buffers and parts of a network."""
    space = own(net)
    for name in ("_parameters", "_buffers", "_modules"):
        some = space.get(name)
        if isclass(type(some), dict):
            yield name, some


def attribute(v, name):
    """v.name, if that is only a look."""
    if type(v) is Like:
        return Like(attribute(v.value, name)) if kind(v.value) in ("frame", "polars", "lazy") else unknown()
    t = type(v)
    k = kind(v)
    space = own(v)
    if k == "module":
        return space.get(name, NONE) if name in space else unknown()
    if k == "class":
        members = space_of_class(v, "_member_map_")
        if type(members) is dict and name in members:
            return members[name]
        raw, _ = static(v, name)
        if type(raw) in (staticmethod, classmethod):
            return raw.__get__(None, v) if type(raw.__func__) is types.FunctionType else unknown()
        return unknown() if raw is NONE else raw
    if static(t, "__getattribute__")[1] is not object and top(t) not in OPEN:
        unknown()
    raw, owner = static(t, name)
    if raw is NONE:
        if name in space:
            return space[name]
        if k == "network":
            for _, some in parts(v):
                if name in some:
                    return some[name]
        elif k in ("frame", "polars", "lazy", "group"):
            return column(v, name)
        elif k == "dict" and bunch(t):
            return dict.get(v, name, NONE) if name in v else unknown()
        unknown()
    how = type(raw)
    if how in FUNCTIONS:
        return space[name] if name in space else raw.__get__(v, t)
    if how is types.MemberDescriptorType or how is types.GetSetDescriptorType and top(owner) in OPEN or name_of(how) == "_tuplegetter":
        try:
            return raw.__get__(v, t)
        except Exception:
            unknown()
    if name in LOOKS and top(owner) in ("pandas", "polars") and k != "lazy":
        return getattr(v, name)
    if how in (staticmethod, classmethod):
        return raw.__get__(None, t) if type(raw.__func__) is types.FunctionType else unknown()
    if static(how, "__get__")[0] is NONE:
        return space.get(name, raw)
    if name in space and static(how, "__set__")[0] is NONE:
        return space[name]
    unknown()


def unknown():
    raise Unknown


def space_of_class(c, name):
    return dict_of(c).get(name)


def bunch(t):
    """sklearn's datasets: a dict whose keys are attributes too."""
    return name_of(t) == "Bunch" and top(t) == "sklearn"


def column(v, name):
    """One column of a table."""
    k = kind(v)
    if type(v) is Like or k == "group":
        return Like(column(v.value if type(v) is Like else v.obj, name))
    if k == "frame":
        at = v.columns.get_loc(name) if name in v.columns else unknown()
        if type(at) is slice and v.columns.nlevels > 1:
            return Like(v.iloc[:0, at].droplevel(0, axis=1))
        return v.iloc[:, at] if type(at) is int else unknown()
    if k == "polars":
        return v.get_column(name) if name in v.columns else unknown()
    unknown()


def item(v, key):
    """v[key], if that is only a look."""
    if type(v) is Like:
        inner = v.value
        got = item(inner, key)
        return got if type(got) is Like else Like(got)
    t, k = type(v), kind(v)
    if k in ("frame", "polars", "group"):
        if key is ANY or type(key) is slice:
            return Like(v)
        if type(key) is list:
            return Like(v.iloc[:0][key] if k == "frame" else v)
        return column(v, key)
    if k in ("loc", "iloc"):
        table = v.obj
        if kind(table) != "frame":
            unknown()
        rows, what = key if type(key) is tuple and len(key) == 2 else (key, slice(None))
        if what is ANY or type(what) is slice:
            return Like(table)
        if type(what) is list:
            return Like(table.iloc[:0].loc[:, what] if k == "loc" else table.iloc[:0, what])
        got = column(table, what) if k == "loc" else table.iloc[:, what]
        return got if type(rows) is slice and rows == slice(None) else Like(got)
    if k in ("series", "column") and (key is ANY or type(key) is slice):
        return Like(v)
    if key is ANY:
        unknown()
    if k == "dict" and home_of(static(t, "__getitem__")[1]) in ("builtins", "collections") or bunch(t):
        got = dict.get(v, key, NONE)
        return unknown() if got is NONE else got
    if k == "network":
        if top(static(t, "__getitem__")[1] or object) != "torch":
            unknown()
        some = dict(parts(v)).get("_modules", {})
        if type(key) is int:
            return list(some.values())[key]
        return some[key] if type(key) is str else unknown()
    if type(key) is not slice or t in (list, tuple, str, bytes, range):
        if type(key) is slice and t is not range and len(range(*key.indices(len(v)))) > 10_000:
            return Like(v)
        if t in (list, tuple, str, bytes, range):
            return v[key]
    if k == "array" and top(t) == "numpy" and name_of(t) != "MaskedArray" or k == "tensor":
        if all(type(i) in (int, slice, type(None), type(...)) for i in (key if type(key) is tuple else (key,))) or k == "array" and type(key) is str:
            return (v.detach() if k == "tensor" else v)[key]
    unknown()


# ── Reading an expression ────────────────────────────────────────────────────


class Space:
    """The names of the session, but for those that mean something else where one writes: arguments, variables of a function."""

    def __init__(self, names, mine=()):
        self.names = names
        self.mine = set(mine)

    def __getitem__(self, name):
        if name in self.mine:
            unknown()
        return self.names[name] if name in self.names else vars(builtins).get(name, NONE)


def find(node, space):
    if type(node) is str:
        node = ast.parse(f"({node}\n)", mode="eval").body
    k = type(node)
    if k is ast.Name:
        v = space[node.id]
        return unknown() if v is NONE else v
    if k is ast.Attribute:
        return attribute(find(node.value, space), node.attr)
    if k is ast.Subscript:
        return item(find(node.value, space), key_of(node.slice, space))
    if k is ast.Call and type(node.func) is ast.Attribute:
        v, does = find(node.func.value, space), node.func.attr
        inner = kind(v.value if type(v) is Like else v)
        if does in SAME and inner in ("frame", "series", "polars", "lazy", "column", "group"):
            return Like(v)
        if does == "get" and inner == "dict" and node.args:
            return item(v, key_of(node.args[0], space))
    unknown()


def key_of(node, space):
    """What stands between brackets, where it is written out or a plain value; everything else is ANY."""
    k = type(node)
    if k is ast.Constant:
        return node.value
    if name_of(k) == "Index":  # until Python 3.8
        return key_of(node.value, space)
    if k is ast.UnaryOp and type(node.op) is ast.USub and type(node.operand) is ast.Constant and type(node.operand.value) in (int, float):
        return -node.operand.value
    if k in (ast.Tuple, ast.List) or name_of(k) == "ExtSlice":
        all_ = [key_of(n, space) for n in getattr(node, "elts", None) or getattr(node, "dims", [])]
        if k is ast.List:
            return all_ if all_ and all(type(x) in (str, int) for x in all_) else ANY
        return tuple(all_)
    if k is ast.Slice:
        ends = [None if n is None else key_of(n, space) for n in (node.lower, node.upper, node.step)]
        return slice(*ends) if all(type(e) in (int, type(None)) for e in ends) else ANY
    if k in (ast.Name, ast.Attribute, ast.Subscript):
        try:
            v = find(node, space)
        except Unknown:
            return ANY
        return v if type(v) in PLAIN else ANY
    return ANY


# ── What a value is, in two words and in a few more ──────────────────────────


def cut(text, most):
    return text if len(text) <= most else text[: most - 1] + "…"


def many(n, what):
    return f"{n:,} {what}" + ("" if n == 1 else "s")


def number(x, digits=4):
    """A number in a few digits, all of those before the point: 26880, not 2.688e+04."""
    if type(x) is float:
        return f"{x:.0f}" if 10**digits - 0.5 <= abs(x) < 1e12 else f"{x:.{digits}g}"
    return say(x, 24)


def lined(column, digits=4):
    """Numbers that stand below each other, with as many digits behind the point as the one that has the most."""
    words = [cell(x, digits) for x in column]
    real = [type(x) is float and x - x == 0 for x in column]
    behind = [w.partition(".")[2] for w, r in zip(words, real) if r]
    if any("e" in w for w, r in zip(words, real) if r):
        return words
    return [f"{x:.{max(map(len, behind))}f}" if r else w for x, w, r in zip(column, words, real)]


def say(v, room=80, deep=0):
    """A value as one would write it, as long as it is plain; else what kind of thing it is."""
    t = type(v)
    if t in (bool, type(None), complex, range, slice, type(...)):
        return cut(repr(v), room)
    if t is int:
        return cut(repr(v), room) if v.bit_length() < 2000 else f"a number of {v.bit_length():,} bits"
    if t is float:
        return number(v, 6) if deep else repr(v)
    if t in (str, bytes):
        return repr(v) if len(v) <= room else repr(v[:room]) + "…"
    if t in (list, tuple, set, frozenset, dict) or t in (collected("deque"), collected("OrderedDict")):
        if not len(v):
            return repr(v)
        ends = "()" if t is tuple else "[]" if t in (list, collected("deque")) else "{}"
        if deep > 1:
            return ends[0] + "…" + ends[1]
        out, long = [], 0
        for x in itertools.islice(v.items() if isclass(t, dict) else v, 12):
            word = f"{say(x[0], 24, deep + 1)}: {say(x[1], 24, deep + 1)}" if isclass(t, dict) else say(x, 32, deep + 1)
            long += len(word) + 2
            if out and long > room:
                break
            out.append(word)
        more = ", …" if len(out) < len(v) else "," if t is tuple and len(v) == 1 else ""
        return ends[0] + ", ".join(out) + more + ends[1]
    k = kind(v)
    if k == "scalar" and top(t) == "numpy":
        return cut(str(v), room)
    if k == "class":
        return name_of(v)
    if k == "function":
        return named(v) + "()"
    if name_of(t) in ("dtype", "device", "Size", "layout") and top(t) == "torch" or isdtype(v):
        return cut(str(v), room)
    if home_of(t) in KNOWN:
        return cut(repr(v), room)
    if top(t) == "pandas" and name_of(t) in ("Timestamp", "Timedelta", "NaTType", "NAType", "Interval", "Period"):
        return cut(re.sub(r" 00:00:00$", "", str(v)), room)
    if isclass(t, enum.Enum):
        return f"{name_of(t)}.{own(v).get('_name_', '?')}"
    return short(v)


# Python's own that say what they are in a few words. A class of the owner's that is made from one has another home.
KNOWN = ("datetime", "decimal", "re", "fractions", "pathlib", "pathlib._local", "uuid", "zoneinfo")


def collected(name):
    return getattr(sys.modules.get("collections"), name, None)


def isdtype(v):
    return any(home_of(c) in ("numpy", "numpy.dtypes") and name_of(c) == "dtype" for c in line_of(type(v)))


def named(f):
    """The name of a function."""
    f = f.__func__ if type(f) is types.MethodType else f
    n = getattr(f, "__name__", None) if kind(f) == "function" else None
    return n if type(n) is str else name_of(type(f))


def dims(v):
    """The shape of an array or a tensor."""
    if kind(v) == "array":
        return tuple(sys.modules["numpy"].ndarray.shape.__get__(v))
    return tuple(v.shape)


def dtype(v):
    if kind(v) == "array":
        return str(sys.modules["numpy"].ndarray.dtype.__get__(v))
    return str(v.dtype).replace("torch.", "")


def short(v):
    """What it is in two words: "DataFrame 1,204 × 6", "Tensor (4, 8)"."""
    if type(v) is Like:
        v = v.value
        return "column" if kind(v) in ("series", "column") else name_of(type(v))
    t, k = type(v), kind(v)
    name = name_of(t)
    if k == "plain":
        return "None" if v is None else f"{name} {say(v, 20)}"
    if k in ("frame", "polars"):
        return f"{name} {v.shape[0]:,} × {v.shape[1]:,}"
    if k in ("series", "column", "index"):
        return f"{name} of {len(v):,} {v.dtype}"
    if k in ("array", "tensor"):
        shape = dims(v)
        return f"{name} {shape}" if shape or not still(v) else f"{name} {number(v.item())}"
    if k == "scalar":
        return f"{name} {say(v, 20)}"
    if k in ("function", "class", "module"):
        return "method" if t in METHODS else k
    if k == "network":
        n = len(dict(parts(v)).get("_modules", ()))
        return f"{name}, {many(n, 'part')}" if n else name
    if k == "dict":
        return f"{name} of {many(dict.__len__(v), 'key')}"
    if t in (list, tuple, set, frozenset) or t is collected("deque"):
        return f"{name} of {len(v):,}"
    return name


def still(v):
    """Whether its numbers can be read without waiting for anything: not those of a graphics card, nor those nobody has yet."""
    if kind(v) == "array":
        return top(type(v)) == "numpy" and name_of(type(v)) in ("ndarray", "matrix", "memmap")
    return v.device.type == "cpu" and str(v.layout) == "torch.strided" and not v.is_quantized and not v.is_neg() and not v.is_conj()


# ── A closer look, for the pointer that rests on a name ──────────────────────


def tell(v):
    """What it is now: `what` in words, and as it fits a `value`, a `table`, `rows` of names and values, a signature, a description."""
    t, k = type(v), kind(v)
    what = [name_of(t)]
    out = {"what": what}
    if type(v) is Like:
        unknown()
    if k == "plain":
        if v is None:
            return {"what": ["None"]}
        if t in (str, bytes) and len(v) > 40:
            what.append(many(len(v), "character" if t is str else "byte"))
        out["value"] = say(v, 300)
    elif k in ("frame", "polars"):
        high, wide = v.shape
        what.append(f"{many(high, 'row')} × {many(wide, 'column')}")
        out["table"] = first(v)
    elif k in ("series", "column", "index"):
        what += [str(v.dtype), many(len(v), "value")]
        some = v.head(8).to_list() if k == "column" else (v.iloc if k == "series" else v)[:8].tolist()
        out["value"] = ", ".join(say(x, 24, 1) for x in some) + (", …" if len(v) > 8 else "")
        if k == "series":
            about_column(v, what)
    elif k in ("array", "tensor"):
        numbers(v, what, out)
    elif k == "scalar":
        out["value"] = say(v)
    elif k == "module":
        space = own(v)
        name, version = space.get("__name__"), space.get("__version__")
        out["what"] = ["module"] + ([f"version {version}"] if type(version) is str else [])
        if type(name) is str:
            out["name"] = name
    elif k == "function" or k == "class":
        out.update(what=[short(v)], name=named(v) if k == "function" else name_of(v), **callable_(v))
    elif k == "network":
        network(v, what, out)
    elif k == "group":
        what.append(f"by {say(own(v).get('keys'), 60, 1)}")
    elif k == "dict":
        what.append(many(dict.__len__(v), "key"))
        rows(out, dict.items(v), dict.__len__(v))
    elif t in (list, tuple, set, frozenset, collected("deque")):
        what.append(many(len(v), "item"))
        if len(v):
            out["value"] = say(v, 160)
    elif isclass(t, enum.Enum) or say(v) != short(v):
        out["value"] = say(v, 160)
    else:
        thing(v, what, out)
    return out


def rows(out, pairs, count, most=6, how=lambda v: say(v, 60, 1)):
    some = [[cut(x, 32) if type(x) is str else say(x, 24), how(y)] for x, y in itertools.islice(pairs, most)]
    if some:
        out["rows"] = some
        if count > most:
            out["more"] = count - most


def first(v, high=3, wide=6):
    """The first rows of a table."""
    if kind(v) == "polars":
        some = v[:, :wide].head(high)
        columns, types_ = some.columns, some.dtypes
        cells = [some.get_column(c).to_list() for c in columns]
        index = None
    else:
        some = v.iloc[:high, :wide]
        columns, types_ = some.columns.tolist(), some.dtypes.tolist()
        cells = [some.iloc[:, i].tolist() for i in range(some.shape[1])]
        index = [cell(i) for i in some.index.tolist()]
    return {
        "columns": [cell(c) for c in columns],
        "types": [str(d).lower() for d in types_],
        "rows": [list(r) for r in zip(*(lined(c, 6) for c in cells))],
        **({"index": index} if index else {}),
        "high": v.shape[0],
        "wide": v.shape[1],
    }


def cell(x, digits=6):
    return cut(" ".join(x[:200].split()), 28) if type(x) is str else number(x, digits) if type(x) is float else say(x, 28, 1)


def about_column(v, what):
    """How many are missing, and from where to where they go."""
    n, of = v.shape[0], v.dtype.kind
    if not 0 < n <= (LARGE if of in "iufbM" else LARGE // 10) or top(type(v.dtype)) not in ("numpy", "pandas"):
        return
    gone = int(v.isna().sum())
    if gone:
        what.append(f"{gone:,} missing")
    if of in "iufM" and gone < n and name_of(type(v.dtype)) != "CategoricalDtype":
        what.append(" to ".join(number(x.item() if kind(x) == "scalar" else x) for x in (v.min(), v.max())))


def numbers(v, what, out):
    """An array or a tensor: what is in it, where it is, and its first numbers."""
    shape = dims(v)
    what += [dtype(v), str(shape)]
    if kind(v) == "tensor":
        what.append(f"on {v.device}")
        if v.requires_grad:
            what.append("needs grad")
        if v.is_leaf and v.grad is not None:
            what.append("has a grad")
    if not still(v) or 0 in shape:
        return
    v = v.detach() if kind(v) == "tensor" else v
    size = 1
    for n in shape:
        size *= n
    if len(shape) < 3:
        some = v if not shape else v[:8] if len(shape) == 1 else v[:4, :6]
        out["value"] = laid(some.tolist(), shape)
    if 8 < size <= LARGE and name_of(type(v)) != "memmap":
        np = sys.modules.get("numpy")
        a = v if kind(v) == "array" else v.numpy() if np and dtype(v) != "bfloat16" else None
        if a is not None and a.dtype.kind in "iuf":
            low, high = a.min(), a.max()
            what.append("has NaN" if low != low else f"{number(low.item())} to {number(high.item())}")


def laid(some, shape):
    """Numbers in rows and columns, right below each other."""
    if not shape:
        return number(some)
    if len(shape) == 1:
        return "[" + ", ".join(number(x) for x in some) + (", …]" if shape[0] > len(some) else "]")
    columns = [lined(c) for c in zip(*some)]
    columns = [[w.rjust(max(map(len, c))) for w in c] for c in columns]
    end = ", …]" if shape[1] > len(columns) else "]"
    lines = ["[" + ", ".join(r) + end for r in zip(*columns)]
    return "[" + ",\n ".join(lines) + (",\n …]" if shape[0] > len(some) else "]")


def network(v, what, out):
    """How large a network is, where it is, and what it is made of."""
    count, places, todo, seen = 0, [], [v], set()
    until = time.perf_counter() + SOON / 2
    while todo:
        net = todo.pop()
        if id(net) in seen or kind(net) != "network":
            continue
        seen.add(id(net))
        if time.perf_counter() > until:
            count = 0
            break
        some = dict(parts(net))
        for p in some.get("_parameters", {}).values():
            if kind(p) == "tensor" and id(p) not in seen:
                seen.add(id(p))
                count += p.numel()
                if str(p.device) not in places:
                    places.append(str(p.device))
        todo += some.get("_modules", {}).values()
    if count:
        what.append(many(count, "parameter"))
    if places:
        what.append("on " + " and ".join(places[:3]))
    training = own(v).get("training")
    if type(training) is bool and count:
        what.append("in training" if training else "in evaluation")
    inside = dict(parts(v)).get("_modules", {})
    if inside:
        rows(out, inside.items(), len(inside), 8, layer)
    else:
        rows(out, dict(parts(v)).get("_parameters", {}).items(), len(dict(parts(v)).get("_parameters", {})))


def layer(net):
    """One of torch's own layers with its settings, `Linear(4, 16)`; one of the owner's by its name."""
    t = type(net)
    if top(t) != "torch" or top(static(t, "extra_repr")[1] or object) != "torch" or dict(parts(net)).get("_modules"):
        return short(net)
    return cut(f"{name_of(t)}({net.extra_repr()})", 60)


def thing(v, what, out):
    """Any other object: what stands in it under a name of its own."""
    space = own(v)
    if type(v) in (types.GeneratorType, types.CoroutineType):
        what.append({"GEN_CREATED": "not begun", "GEN_SUSPENDED": "begun", "GEN_CLOSED": "used up", "CORO_CREATED": "not awaited"}.get(inspect.getgeneratorstate(v) if type(v) is types.GeneratorType else inspect.getcoroutinestate(v), "at work"))  # fmt: skip
        return
    fields = static(type(v), "_fields")[0]
    if isclass(type(v), tuple) and type(fields) is tuple:
        return rows(out, zip(fields, tuple.__iter__(v)), len(fields))
    pairs = [(n, x) for n, x in list(space.items()) if type(n) is str and n[:1] != "_"]
    home = top(type(v))
    if home == "sklearn":  # what it has learned comes before how it was set
        pairs.sort(key=lambda p: p[0][-1] != "_")
        what.append("fitted" if pairs and pairs[0][0][-1] == "_" else "not fitted")
    if home == "torch" and type(space.get("param_groups")) is list:
        what += [f"{n} {say(g[n], 20, 1)}" for g in space["param_groups"][:1] for n in ("lr", "momentum", "weight_decay") if g.get(n)]
    elif home != "matplotlib":  # its figures are full of names that say nothing
        rows(out, pairs, len(pairs))


# ── Functions ────────────────────────────────────────────────────────────────


def callable_(f):
    """The signature and the first words of the description of a function or a class, both as they are now."""
    out = {}
    sign = signature(f)
    if sign:
        out["sign"] = sign[0]
    begins, more = summary(doc(f))
    if begins:
        out.update(doc=begins, rest=more)
    return out


def summary(text):
    """The first paragraph of a description that is no signature, and whether there is more."""
    paragraphs = [p for p in text.split("\n\n") if p.strip("\n -") and not FIRST.match(p.partition("\n--")[0])]
    return (cut(paragraphs[0], 600), len(paragraphs) > 1 or len(paragraphs[0]) > 600) if paragraphs else ("", False)


def about(v, name, source=False):
    """All there is to say, for `name?` and `name??`."""
    k = kind(v)
    out = {**tell(v), "name": name}
    out.pop("rest", None)
    of = v if k in ("function", "class", "module") else type(v)
    # What a list or a dictionary is, everybody knows; of this one there is something to say.
    text = module_doc(v) if k == "module" else doc(of) if of is v or top(of) != "builtins" else ""
    out["doc"] = cut(text, 100_000)
    if of is v or top(of) != "builtins":
        try:
            of = inspect.unwrap(inner(of) if name_of(type(of)) == "partial" else of)
            path, lines, line = source_of(of)
        except (OSError, TypeError, ValueError):  # written in C, or in a place that is gone
            path = ""
        cell = re.match(r"<cell (\d+)>$", path)
        if cell:
            out.update(cell=int(cell[1]), line=max(1, line))
        elif path and path[0] != "<":
            out.update(path=path, line=max(1, line))
        if path and source and k != "module":
            out["source"] = cut(inspect.cleandoc("\n" + "".join(lines)) if lines[0][:1].isspace() else "".join(lines), 200_000)
    return out


def source_of(f):
    """The file of a function or a class, its lines, and the number of the first."""
    if kind(f) == "class" and home_of(f) == "__main__":  # Python looks for a class in the file of its module, and a cell is none
        begins = re.compile(rf"[ \t]*class[ \t]+{name_of(f)}\b")
        for path, entry in reversed(list(linecache.cache.items())):
            if path[:6] == "<cell " and len(entry) == 4:
                for i, text in enumerate(entry[2]):
                    if begins.match(text):
                        return path, inspect.getblock(entry[2][i:]), i + 1
    lines, line = inspect.getsourcelines(f)
    return inspect.getsourcefile(f) or "", lines, line


def module_doc(v):
    text = own(v).get("__doc__")
    return inspect.cleandoc(text) if type(text) is str else ""


def doc(f):
    if kind(f) == "class":
        text = dict_of(f).get("__doc__")
        if type(text) is not str:
            init = static(f, "__init__")[0]
            text = init.__doc__ if type(init) is types.FunctionType else None
    else:
        f = f.__func__ if type(f) is types.MethodType else inner(f) if name_of(type(f)) == "partial" else f
        text = f.__doc__ if kind(f) == "function" else None
    return inspect.cleandoc(text) if type(text) is str and text.strip() else ""


def inner(f):
    return sys.modules["functools"].partial.func.__get__(f)


FIRST = re.compile(r"^\s*(?:[\w.]+\s*=\s*)?[\w.]*?(\w+)\((.*?)\)\s*(?:->.*)?$", re.S)


# Since 3.14 annotations are code that runs when somebody asks for them. As text they are only read.
WORDS = {"annotation_format": __import__("annotationlib").Format.STRING} if sys.version_info >= (3, 14) else {}


def called(v):
    """What runs when something that is no function is called: of a network its `forward`."""
    raw = static(type(v), "forward" if kind(v) == "network" else "__call__")[0]
    return raw.__get__(v, type(v)) if type(raw) is types.FunctionType else unknown()


def signature(f):
    """How it is called, as (text, [(part of the text, name)]). What is written in C often has it in its description alone."""
    k, t = kind(f), type(f)
    name = name_of(f) if k == "class" else named(f)
    if k == "class":
        if type(f) is not type and home_of(type(f)) not in ("abc", "enum"):
            return None  # its class decides what a call does
    elif k != "function":
        name, f = name_of(t), called(f)
    elif name_of(t) == "partial":
        name = named(inner(f))
    try:
        params = list(inspect.signature(f, **WORDS).parameters.values())
    except Exception:
        params = None
    if params is None or type(f) not in (types.FunctionType, types.MethodType) and [p.name for p in params] == ["args", "kwargs"]:
        return written(doc(f), name)
    out = []
    for i, p in enumerate(params):
        if p.kind is p.KEYWORD_ONLY and not any(q.kind in (p.VAR_POSITIONAL, p.KEYWORD_ONLY) for q in params[:i]):
            out.append(("*", ""))
        text = {p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name
        noted = "" if p.annotation is p.empty else note(p.annotation)
        text += f": {noted}" if noted else ""
        if p.default is not p.empty:
            text += (" = " if noted else "=") + (say(p.default, 40, 1) if kind(p.default) or type(p.default) in (list, tuple) else "…")
        out.append((text, p.name))
        if p.kind is p.POSITIONAL_ONLY and (i + 1 == len(params) or params[i + 1].kind is not p.POSITIONAL_ONLY):
            out.append(("/", ""))
    return f"{name}({', '.join(x for x, _ in out)})", out


def note(a):
    """An annotation, where it is short."""
    if type(a) is type:
        return name_of(a)
    return a if type(a) is str and len(a) < 40 else ""


def written(text, name):
    """The signature in the first line of a description: "add(x1, x2, /, out=None, *, where=True, …)"."""
    head = text.split("\n\n")[0]
    m = FIRST.match(head)
    if not m or m[1] != name or len(head) > 600:
        return None
    out, depth, word = [], 0, ""
    for c in re.sub(r"\s+", " ", m[2]) + ",":
        depth += (c in "([{") - (c in ")]}")
        if c == "," and depth <= 0:
            word = word.strip()
            if word:
                out.append((word, "".join(re.findall(r"\w+", word.partition("=")[0])[:1])))
            word = ""
        else:
            word += c
    return f"{name}({', '.join(x for x, _ in out)})", out


def call(v, at, of):
    """The parameters of what is being called, and the one that is written: `at` counts them, or is a name. `of`: how it is written."""
    if type(v) is Like:
        unknown()
    function = kind(v) in ("function", "class")
    sign = signature(v)
    if not sign:
        unknown()
    label, params = sign
    if not function and of.rpartition(".")[2].isidentifier():
        label = of.rpartition(".")[2] + label[label.index("(") :]
    real = [i for i, (_, n) in enumerate(params) if n]
    active = -1
    if type(at) is str:
        active = next((i for i, (_, n) in enumerate(params) if n == at), -1)
        if active < 0:
            active = next((i for i, (x, _) in enumerate(params) if x.startswith("**")), -1)
    elif real:
        before = [i for i in real if not params[i][0].startswith("**")]
        star = next((i for i in before if params[i][0].startswith("*")), None)
        if at < len(before) and (star is None or before[at] <= star):
            active = before[at]
        elif star is not None:
            active = star
    text = summary(doc(v if function else called(v)))[0]
    return {"label": label, "parts": [x for x, _ in params], "active": active, "doc": text}


# ── What may be written next ─────────────────────────────────────────────────
#
# Rows of [what is written, kind, two words about it, whether it stands before what the text alone suggests]. Keys that are no
# strings carry a fifth: how they are written.


def members(v, typed):
    """What may follow a point."""
    out = []
    hidden = typed[:1] == "_"

    def add(name, kind_, about, first=0):
        if type(name) is str and name.isidentifier() and (name[0] != "_" or hidden) and len(out) < MOST:
            out.append([name, kind_, about, first])

    if type(v) is Like:
        v = v.value
    k, t = kind(v), type(v)
    if k in ("frame", "polars", "lazy", "group"):
        for name, about in columns(v):
            if type(name) is str and not keyword.iskeyword(name) and static(t, name)[0] is NONE:
                add(name, "column", about, 1)
    if k == "network":
        for _, some in parts(v):
            for name, x in some.items():
                add(name, "field", short(x), 1)
    if k == "dict" and bunch(t):
        for name, x in dict.items(v):
            add(name, "field", short(x), 1)
    if k == "module":
        # What a module has only taken from others is no part of it.
        space = own(v)
        shown = space.get("__all__")
        name = space.get("__name__")
        library = name.partition(".")[0] if type(name) is str else ""
        shown = set(x for x in shown if type(x) is str) if type(shown) in (list, tuple) else None
        for n, x in list(space.items()):
            inner = kind(x)
            if inner == "module":
                home = own(x).get("__name__")
                foreign = type(home) is str and not home.startswith(f"{name}.")
            else:
                home = home_of(x) if inner == "class" else getattr(x, "__module__", None) if inner == "function" else home_of(type(x))
                foreign = shown is None and type(home) is str and home.partition(".")[0] not in (library, "builtins")
                foreign = foreign and (inner in ("class", "function") or home == "__future__")
            if foreign or shown is not None and n not in shown and not hidden:
                continue
            add(n, inner if inner in ("module", "class", "function") else "field", short(x))
        return sorted(out, key=lambda r: (r[0][0] == "_", r[0].lower()))
    if k == "class":
        of = v
        entries = space_of_class(v, "_member_map_")
        for n in entries if type(entries) is dict else ():
            add(n, "field", name_of(v), 1)
    else:
        of = t
        for n, x in list(own(v).items()):
            add(n, "field", short(x), 1)
    seen = {r[0] for r in out}
    for c in line_of(of):
        if c is object and not hidden:
            continue
        for n, x in list(dict_of(c).items()):
            if n in seen:
                continue
            seen.add(n)
            how = type(x)
            if how in FUNCTIONS or how in (staticmethod, classmethod):
                add(n, "method", "method")
            elif name_of(how) == "_tuplegetter" and k != "class":
                add(n, "field", short(x.__get__(v, t)), 1)
            elif how is property or how in (types.GetSetDescriptorType, types.MemberDescriptorType) or static(how, "__get__")[0] is not NONE:
                add(n, "property", "property")
            else:
                add(n, "field", short(x))
    # What stands in the thing itself keeps its order, what its class gives is found by the alphabet.
    return [r for r in out if r[3]] + sorted((r for r in out if not r[3]), key=lambda r: (r[0][0] == "_", r[0].lower()))


def columns(v, typed=""):
    """The columns of a table, and what is in each. Of very many, those with the letters that are written already."""
    k = kind(v)
    table = v.obj if k == "group" else v
    if kind(table) == "frame":
        names, of = table.columns[: 50 * MOST].tolist(), table.dtypes.iloc
        if table.columns.nlevels > 1:  # `t["a"]` is all of them that are called ("a", …)
            above = [n[0] for n in names]
            return [(n, many(above.count(n), "column")) for n in list(dict.fromkeys(above))[:MOST]]
    elif kind(table) == "polars":
        names, of = table.columns, table.dtypes
    else:
        return []  # what is lazy would have to work for it
    at = [i for i, n in enumerate(names) if type(n) is str and typed.lower() in n.lower()] if len(names) > MOST and typed else range(len(names))
    return [(names[i], f"{str(of[i]).lower()} column") for i in at[: MOST + 1]]


class Some(list):
    """Not all there are: it is asked again with the next letter."""


def keys(v, place=0, typed=""):
    """What may stand between brackets: (key, two words). Of very many, those with the letters that are written already."""
    if type(v) is Like:
        v = v.value
    k, t = kind(v), type(v)
    if k in ("loc", "iloc"):
        table = v.obj
        if k == "loc" and place == 1 and kind(table) == "frame":
            return columns(table, typed)
        index = table.index
        # Rows with names. Numbers nobody wants to choose from a list.
        if k == "loc" and place == 0 and kind(table) in ("frame", "series") and str(index.dtype) in ("object", "str", "string", "category"):
            return [(n, "row") for n in index[:200].tolist()]
        return []
    if place:
        return []
    if k in ("frame", "polars", "group"):
        return columns(v, typed)
    if k == "dict":
        pairs, count = dict.items(v), dict.__len__(v)
        if count > MOST and typed:
            every, names, low, until = iter(dict.keys(v)), [], typed.lower(), time.perf_counter() + LONG
            for at in range(0, count, 10_000):
                names += [n for n in itertools.islice(every, 10_000) if low in (n.lower() if type(n) is str else str(n) if type(n) is int else "")]
                if len(names) > MOST or time.perf_counter() > until:
                    break
            found = [(n, short(dict.__getitem__(v, n))) for n in names[: MOST + 1]]
            return found if at + 10_000 >= count else Some(found)
        return [(n, short(x)) for n, x in itertools.islice(pairs, MOST + 1)]
    if k == "network":
        some = dict(parts(v)).get("_modules", {})
        return [(int(n) if n.isdigit() else n, short(x)) for n, x in some.items()] if top(static(t, "__getitem__")[1] or object) == "torch" else []
    if k == "array":
        fields = sys.modules["numpy"].ndarray.dtype.__get__(v).names or ()
        return [(n, "field") for n in fields]
    if name_of(t) == "NpzFile" and top(t) == "numpy":
        return [(n, "array") for n in own(v).get("files", ())]
    if name_of(t) == "_Environ" and home_of(t) == "os":
        return [(os.fsdecode(n), "variable") for n in own(v)["_data"]]
    return []


def choices(all_, typed, quoted):
    """Keys as rows. Between quotes only words can stand; without them each is written the way it has to be."""
    out, seen = [], set()
    some = [x for x in all_ if type(x[0]) is str or not quoted and all(type(k) in PLAIN for k in (x[0] if type(x[0]) is tuple else x[:1]))]
    if len(some) > MOST:
        some = [x for x in some if typed.lower() in str(x[0]).lower()]
    for n, about in some[:MOST]:
        kind_ = "column" if about.endswith("column") else "key"
        if type(n) is str and n in seen:
            continue
        seen.add(n if type(n) is str else None)
        out.append([n, kind_, about, 1] if type(n) is str else [say(n), kind_, about, 1, repr(n)])
    return out, len(some) > MOST or type(all_) is Some


def inside(v, place, typed, quoted):
    """The keys of something as a list, and whether to ask again with the next letter: not all that there are were looked at."""
    v = v.value if type(v) is Like else v
    rows_, more = choices(keys(v, place, typed), typed, quoted)
    return {"list": rows_, "more": more or kind(v) == "dict" and dict.__len__(v) > MOST}


# Parameters that take the name of a file, whatever the function is called.
FILES = {"file", "filename", "file_name", "filepath", "file_path", "fname", "path", "filepath_or_buffer", "path_or_buf", "path_or_buffer", "dir", "directory", "folder", "dirname", "root", "root_dir", "data_dir", "src", "dst", "pathname"}  # fmt: skip
# Methods of tables whose words are names of columns, those where only the keys of a dict are, and the arguments that take one.
OF_COLUMNS = {"groupby", "group_by", "sort_values", "sort", "drop", "set_index", "merge", "join", "pivot", "pivot_table", "melt", "nlargest", "nsmallest", "plot", "scatter", "line", "bar", "barh", "area", "pie", "hexbin", "hist", "boxplot", "box", "value_counts", "dropna", "drop_duplicates", "duplicated", "explode", "pop", "select", "reindex", "unique", "filter"}  # fmt: skip
OF_ONE_KEY = {"get", "pop", "setdefault"}  # of a dictionary, and the first two of a table
OF_KEYS = {"agg", "aggregate", "rename", "astype", "fillna", "replace"}
NAMES = {"by", "x", "y", "z", "c", "s", "column", "columns", "subset", "on", "left_on", "right_on", "index", "values", "id_vars", "value_vars", "items", "labels", "keys", "hue", "size", "style", "col", "row", "color", "names", "weights", "yerr", "xerr"}  # fmt: skip


def in_call(m, space):
    """The table or the dictionary whose keys a word among the arguments of a call may name: `df.groupby("`, `d.get("`,
    `sns.scatterplot(data=df, x="`."""
    for c in m.get("calls", ()):
        of, _, does = c["of"].rpartition(".")
        named_ = type(c["at"]) is str
        if named_ and c["at"] not in NAMES:
            continue
        one = does in OF_ONE_KEY and c["at"] == 0
        tables = [of[:-5] if of.endswith(".plot") else of] if one or does in OF_COLUMNS or does in OF_KEYS and m.get("braces") else []
        if c.get("data") and (named_ or c.get("named")):
            tables.append(c["data"])
        for table in filter(None, tables):
            try:
                v = find(table, space)
            except (Unknown, SyntaxError):
                continue
            v = v.value if type(v) is Like else v
            if kind(v) in ("frame", "polars", "group") or one and kind(v) == "dict":
                return v
    return None


def takes_file(c, space):
    """Whether this argument of a call is the name of a file."""
    try:
        sign = signature(find(c["of"], space))
        params = [(x, n) for x, n in sign[1] if n] if sign else []
        at = c["at"]
        return at in FILES if type(at) is str else at < len(params) and params[at][1] in FILES
    except (Unknown, SyntaxError):
        return False


# ── Asked by the desk ────────────────────────────────────────────────────────


class Know:
    def __init__(self, session):
        self.session = session
        self.bound = {}  # which names each cell has made, by its number

    def answer(self, m):
        """`want` says what for: a list, a closer look, all there is to say, the parameters of a call. The answer is JSON."""
        # Should a library warn about what it is asked for, that is no part of what the cells print.
        import warnings

        heard, warnings.showwarning = warnings.showwarning, lambda *_, **__: None
        try:
            return json.dumps({"list": self.list, "tell": self.tell, "call": self.call, "about": self.about, "magics": self.magics}[m["want"]](m))
        except Exception:  # Unknown, half a line that is no Python yet, or something odder than anything foreseen here
            return "null"
        finally:
            warnings.showwarning = heard

    def space(self, m):
        """The names as they are where one writes. One that is made anew above, by a line that never ran, is another there."""
        mine = set(m.get("mine", ()))
        for name, line in m.get("made", {}).items():
            if not self.ran(name, line):
                mine.add(name)
        return Space(self.session.names, mine)

    def ran(self, name, line):
        """Whether the line that makes this name is the one that made it last."""
        sources = self.session.sources
        for i in range(len(sources) - 1, 0, -1):
            if i not in self.bound:
                self.bound[i] = made_in(sources[i])
            if name in self.bound[i]:
                return line in sources[i]
        return False

    def list(self, m):
        space, typed, at = self.space(m), m.get("typed", ""), m["at"]
        if at == "attr":
            return {"list": members(find(m["of"], space), typed)}
        if at in ("key", "text"):
            if m.get("of"):
                return inside(find(m["of"], space), m.get("place", 0), typed, at == "text")
            table = in_call(m, space)
            if table is not None:
                return inside(table, 0, typed, True)
            if m.get("calls") and takes_file(m["calls"][0], space) or m.get("file"):
                return {"files": os.getcwd()}
            return None
        out = []
        if m.get("calls"):
            try:
                sign = signature(find(m["calls"][0]["of"], space))
                out += [[f"{n}=", "parameter", x.partition("=")[2] and "= " + x.partition("=")[2].strip(), 1] for x, n in (sign[1] if sign else ()) if n and x[0] != "*"]
            except (Unknown, SyntaxError):
                pass
        for name, v in list(space.names.items()):
            if name[:1] == "_" and typed[:1] != "_" or name in ("In", "Out") or name in space.mine or len(out) >= MOST:
                continue
            k = kind(v)
            out.append([name, k if k in ("module", "class", "function") else "name", short(v), 0])
        return {"list": out}

    def value(self, m):
        """The value that is meant: an expression, or what a word between quotes names."""
        space = self.space(m)
        if "key" not in m:
            return find(m["of"], space)
        if not m.get("of"):
            table = in_call(m, space)
            return unknown() if table is None else item(table, m["key"])
        v = find(m["of"], space)
        if kind(v) == "loc":
            return column(v.obj, m["key"]) if m.get("place") == 1 else unknown()
        return item(v, m["key"])

    def tell(self, m):
        return {"tell": tell(self.value(m))}

    def about(self, m):
        return {"about": about(self.value(m), m.get("name") or m["of"], m.get("source"))}

    def magics(self, _):
        own = self.session.magics.own
        return {"list": [[n, k, summary(inspect.getdoc(f) or "")[0].partition("\n")[0], 1] for k in own for n, f in own[k].items()]}

    def call(self, m):
        return {"call": call(find(m["of"], self.space(m)), m["arg"], m["of"])}


def made_in(source):
    """The names that a cell makes, as far as it can be read."""
    try:
        tree = ast.parse(re.sub(r"(?m)^([ \t]*)[!%].*$", r"\1pass", source))
    except (SyntaxError, ValueError):
        return set(re.findall(r"(?m)^[ \t]*(\w+)[ \t]*=(?!=)", source))
    out = set()
    for n in ast.walk(tree):
        if type(n) is ast.Name and type(n.ctx) is not ast.Load:
            out.add(n.id)
        elif type(n) in (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef):
            out.add(n.name)
        elif type(n) in (ast.Import, ast.ImportFrom):
            out.update((a.asname or a.name).partition(".")[0] for a in n.names)
    return out
