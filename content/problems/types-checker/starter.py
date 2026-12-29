Type = str | tuple  # "int", "bool" or ("->", argument, result)


def type_of(expr, names: dict[str, Type]) -> Type:
    """The type of an expression, if the names have these types.
    A TypeError if it has none."""
    ...
