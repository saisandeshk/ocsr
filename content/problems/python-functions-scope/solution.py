from collections.abc import Collection
from typing import Any


def resolve(
    name: str, scopes: list[dict[str, Any]], assigned: Collection[str] = ()
) -> Any:
    """What the name leads to, as Python would find it.

    scopes: the names of each scope that have a value now,
    from the inside to the outside.
    assigned: the names that the innermost function assigns to, anywhere in its body.
    """
    if name in assigned and name not in scopes[0]:
        raise UnboundLocalError(
            f"local variable {name!r} is read before it has a value"
        )
    for scope in scopes:
        if name in scope:
            return scope[name]
    raise NameError(f"name {name!r} is not defined")
