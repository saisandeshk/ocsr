from collections.abc import Iterable
from typing import NamedTuple


class Ref(NamedTuple):
    space: str
    at: int


Value = int | Ref


def evacuate(
    source: str, target: str, refs: Iterable[Value], spaces: dict[str, list[Value]]
) -> list[Value]:
    """
    Copies all objects of the space source that can be reached from refs, to the end of
    the space target.
    returns: refs with the new places
    """
    ...


class Heap:
    """New objects go to a small young space, and what survives moves to the old one."""

    def __init__(self, size: int) -> None:
        self.spaces: dict[str, list[Value]] = {"young": [], "old": []}
        self.roots: list[Value] = []
        self.copied = 0
        ...

    def new(self, fields: Iterable[Value]) -> Ref:
        """returns: a new object with these fields"""
        ...

    def get(self, ref: Ref, i: int) -> Value:
        ...

    def set(self, ref: Ref, i: int, value: Value) -> None:
        ...

    def minor(self) -> None:
        """moves the young objects that are in use to the old space"""
        ...

    def major(self) -> None:
        """removes all garbage"""
        ...
