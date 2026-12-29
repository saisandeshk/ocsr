from collections.abc import Callable, Iterable
from typing import Any

Spec = tuple[Callable[[Any], bool], Callable[[Any, Any], bool]]


def broken(function: Callable, spec: Spec, inputs: Iterable) -> list:
    """The inputs for which a function does not keep what the specification promises."""
    requires, ensures = spec
    found = []
    for x in inputs:
        if not requires(x):
            continue
        try:
            kept = ensures(x, function(x))
        except Exception:
            kept = False
        if not kept:
            found.append(x)
    return found


def can_replace(new: Spec, old: Spec, inputs: list, results: list) -> bool:
    """Whether everybody who relies on the old specification can be given
    a function that keeps the new one."""
    for x in inputs:
        if not old[0](x):
            continue
        if not new[0](x):
            return False
        if any(new[1](x, r) and not old[1](x, r) for r in results):
            return False
    return True


def compare(a: Spec, b: Spec, inputs: list, results: list) -> str:
    """How a stands to b: "equal", "stronger", "weaker" or "neither"."""
    forth, back = can_replace(a, b, inputs, results), can_replace(b, a, inputs, results)
    if forth and back:
        return "equal"
    return "stronger" if forth else "weaker" if back else "neither"
