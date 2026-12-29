from collections.abc import Hashable
from typing import Any

Trace = list[tuple[Hashable, str, Any]]


def edges(trace: Trace) -> dict[tuple[Any, Any], set[tuple[Hashable, frozenset]]]:
    """
    trace: (thread, "lock" or "unlock", lock) in the order in which it happened
    returns: for each pair (a, b) of locks where b was taken while a was held, the set
        of (thread, all locks that it held at that moment)
    """
    ...


def deadlocks(trace: Trace) -> list[tuple]:
    """returns: the sorted circles of locks, each beginning with its smallest lock"""
    ...
