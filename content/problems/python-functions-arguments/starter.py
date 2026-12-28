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
    ...
