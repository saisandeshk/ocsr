Type = str | tuple


def replace(type_: Type, found: dict[str, Type]) -> Type:
    """The type with each variable that is a key of found replaced by its value."""
    if isinstance(type_, str):
        return found.get(type_, type_)
    return type_[0], *(replace(part, found) for part in type_[1:])


def unify(equations: list[tuple[Type, Type]]) -> dict[str, Type]:
    """The most general values for the variables that make both sides of each equation
    the same. A TypeError if there are none."""
    found = {}
    todo = list(equations)
    while todo:
        a, b = (replace(side, found) for side in todo.pop())
        if a == b:
            continue
        if is_variable(b):
            a, b = b, a
        if is_variable(a):
            if a in variables(b):
                raise TypeError(f"{a} would have to contain itself, in {b}")
            found = {name: replace(t, {a: b}) for name, t in found.items()}
            found[a] = b
        elif isinstance(a, tuple) and isinstance(b, tuple):
            if a[0] != b[0] or len(a) != len(b):
                raise TypeError(f"{a} is never the same as {b}")
            todo += zip(a[1:], b[1:])
        else:
            raise TypeError(f"{a} is never the same as {b}")
    return found


# Ready to use:


def is_variable(type_: Type) -> bool:
    """Whether a type is a variable such as "'a"."""
    return isinstance(type_, str) and type_.startswith("'")


def variables(type_: Type) -> set[str]:
    """All variables that occur in a type."""
    if isinstance(type_, tuple):
        return set().union(*map(variables, type_[1:]))
    return {type_} if is_variable(type_) else set()
