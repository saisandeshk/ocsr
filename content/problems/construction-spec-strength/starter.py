from collections.abc import Callable, Iterable
from typing import Any

Spec = tuple[Callable[[Any], bool], Callable[[Any, Any], bool]]


def broken(function: Callable, spec: Spec, inputs: Iterable) -> list:
    """The inputs for which a function does not keep what the specification promises."""
    ...


def can_replace(new: Spec, old: Spec, inputs: list, results: list) -> bool:
    """Whether everybody who relies on the old specification can be given
    a function that keeps the new one."""
    ...


def compare(a: Spec, b: Spec, inputs: list, results: list) -> str:
    """How a stands to b: "equal", "stronger", "weaker" or "neither"."""
    ...
