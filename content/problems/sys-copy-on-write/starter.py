from collections.abc import Sequence
from typing import Any


class Memory:
    """The frames of a machine, shared by its processes until one of them writes."""

    def __init__(self, frames: int) -> None:
        self.copies = 0
        ...

    @property
    def used(self) -> int:
        """returns: how many frames are in use"""
        ...

    def start(self, values: Sequence[Any]) -> int:
        """returns: the number of a new process with one page for each value"""
        ...

    def fork(self, pid: int) -> int:
        """returns: the number of a new process that sees the same values"""
        ...

    def read(self, pid: int, page: int) -> Any:
        ...

    def write(self, pid: int, page: int, value: Any) -> None:
        ...

    def exit(self, pid: int) -> None:
        ...
