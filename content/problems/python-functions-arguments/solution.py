from typing import Any


def bind(
    parameters: list[str],
    defaults: dict[str, Any],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> dict[str, Any]:
    """Which value each parameter gets when a function is called with args and kwargs.

    parameters: the names, in order. defaults: for those that have one.
    Raises a TypeError if the call does not fit.
    """
    if len(args) > len(parameters):
        raise TypeError(
            f"takes {len(parameters)} arguments, and {len(args)} were given"
        )
    values = dict(zip(parameters, args))
    for name, value in kwargs.items():
        if name not in parameters:
            raise TypeError(f"there is no parameter {name!r}")
        if name in values:
            raise TypeError(f"{name!r} got two values")
        values[name] = value
    if missing := [
        name for name in parameters if name not in values and name not in defaults
    ]:
        raise TypeError(f"nothing was given for {', '.join(missing)}")
    return {
        name: values[name] if name in values else defaults[name] for name in parameters
    }
