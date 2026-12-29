Type = str | dict | tuple


def is_subtype(a: Type, b: Type) -> bool:
    """Whether a value of the type a can be used wherever a b is expected."""
    if a == b or a == "never" or b == "any" or (a, b) == ("int", "float"):
        return True
    if isinstance(a, dict) and isinstance(b, dict):
        return all(k in a and is_subtype(a[k], b[k]) for k in b)
    if functions(a, b):
        return is_subtype(b[1], a[1]) and is_subtype(a[2], b[2])
    return False


def join(a: Type, b: Type) -> Type:
    """The smallest type that has both a and b as subtypes."""
    if is_subtype(a, b):
        return b
    if is_subtype(b, a):
        return a
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: join(a[k], b[k]) for k in a if k in b}
    if functions(a, b):
        return "->", meet(a[1], b[1]), join(a[2], b[2])
    return "any"


def meet(a: Type, b: Type) -> Type:
    """The largest type that is a subtype of both a and b."""
    if is_subtype(a, b):
        return a
    if is_subtype(b, a):
        return b
    if isinstance(a, dict) and isinstance(b, dict):
        return {**a, **b, **{k: meet(a[k], b[k]) for k in a if k in b}}
    if functions(a, b):
        return "->", join(a[1], b[1]), meet(a[2], b[2])
    return "never"


def functions(a: Type, b: Type) -> bool:
    """Whether both types are those of functions."""
    return isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] == "->"
