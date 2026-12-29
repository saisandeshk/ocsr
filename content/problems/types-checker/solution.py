Type = str | tuple  # "int", "bool" or ("->", argument, result)


def type_of(expr, names: dict[str, Type]) -> Type:
    """The type of an expression, if the names have these types.
    A TypeError if it has none."""
    if isinstance(expr, bool):
        return "bool"
    if isinstance(expr, int):
        return "int"
    if isinstance(expr, str):
        if expr not in names:
            raise TypeError(f"nobody has said what {expr} is")
        return names[expr]
    kind, *parts = expr
    if kind in ("+", "<"):
        for part in parts:
            expect("int", type_of(part, names))
        return "int" if kind == "+" else "bool"
    if kind == "if":
        condition, then, other = (type_of(part, names) for part in parts)
        expect("bool", condition)
        expect(then, other)
        return then
    if kind == "fn":
        x, given, body = parts
        return "->", given, type_of(body, {**names, x: given})
    if kind == "let":
        x, value, body = parts
        return type_of(body, {**names, x: type_of(value, names)})
    function, argument = (type_of(part, names) for part in parts)
    if function[0] != "->":
        raise TypeError(f"{function} is not a function")
    expect(function[1], argument)
    return function[2]


def expect(wanted: Type, found: Type) -> None:
    """A TypeError if the two types are not the same."""
    if wanted != found:
        raise TypeError(f"{wanted} is needed here, and this is {found}")
