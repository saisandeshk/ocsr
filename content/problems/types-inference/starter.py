from _load import load_solution

_types = load_solution("types-unification")
replace, unify, variables = _types.replace, _types.unify, _types.variables

Type = str | tuple


def infer(expr, names: dict[str, Type]) -> Type:
    """The most general type of an expression, with its variables called 'a, 'b, ...
    in the order in which they appear. A TypeError if it has none.

    names: the types of the names that are known. Their variables may stand for
    another type at each use.
    """
    ...


# Ready to use:


def tidy(type_: Type) -> Type:
    """The type with its variables called 'a, 'b, ... in the order of appearance."""
    new = {}

    def walk(t):
        if isinstance(t, tuple):
            for part in t[1:]:
                walk(part)
        elif t.startswith("'"):
            new.setdefault(t, f"'{chr(ord('a') + len(new))}")

    walk(type_)
    return replace(type_, new)
