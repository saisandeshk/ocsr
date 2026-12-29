Type = str | tuple


def replace(type_: Type, found: dict[str, Type]) -> Type:
    """The type with each variable that is a key of found replaced by its value."""
    ...


def unify(equations: list[tuple[Type, Type]]) -> dict[str, Type]:
    """The most general values for the variables that make both sides of each equation
    the same. A TypeError if there are none."""
    ...


# Ready to use:


def is_variable(type_: Type) -> bool:
    """Whether a type is a variable such as "'a"."""
    return isinstance(type_, str) and type_.startswith("'")


def variables(type_: Type) -> set[str]:
    """All variables that occur in a type."""
    if isinstance(type_, tuple):
        return set().union(*map(variables, type_[1:]))
    return {type_} if is_variable(type_) else set()
