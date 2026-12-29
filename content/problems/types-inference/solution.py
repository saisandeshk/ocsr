from itertools import count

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
    equations = []
    fresh = (f"'{n}" for n in count())

    def visit(expr, scope: dict[str, tuple[set[str], Type]]) -> Type:
        """The type of a part. scope: for each name, the variables that are chosen
        anew at each use, and the type."""
        if isinstance(expr, bool):
            return "bool"
        if isinstance(expr, int):
            return "int"
        if isinstance(expr, str):
            if expr not in scope:
                raise TypeError(f"nobody has said what {expr} is")
            general, type_ = scope[expr]
            return replace(type_, {v: next(fresh) for v in general})
        kind, *parts = expr
        if kind == "fn":
            x, body = parts
            argument = next(fresh)
            return "->", argument, visit(body, {**scope, x: (set(), argument)})
        if kind == "let":
            x, value, body = parts
            type_ = visit(value, scope)
            found = unify(equations)
            type_ = replace(type_, found)
            bound = set()
            for general, outer in scope.values():
                bound |= variables(replace(outer, found)) - general
            return visit(body, {**scope, x: (variables(type_) - bound, type_)})
        types = [visit(part, scope) for part in parts]
        if kind == "if":
            equations.extend([(types[0], "bool"), (types[1], types[2])])
            return types[1]
        result = next(fresh)
        equations.append((types[0], ("->", types[1], result)))
        return result

    type_ = visit(expr, {name: (variables(t), t) for name, t in names.items()})
    return tidy(replace(type_, unify(equations)))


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
