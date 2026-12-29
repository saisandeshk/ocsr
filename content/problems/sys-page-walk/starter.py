from typing import NamedTuple


class PageFault(Exception):
    pass


class Page(NamedTuple):
    virtual: int
    physical: int
    size: int
    writable: bool


def split(address: int) -> tuple[list[int], int]:
    """returns: the indices for the four tables, in their order, and the offset"""
    ...


def walk(memory: dict[int, int], root: int, address: int) -> Page:
    """
    memory: the 8-byte entries of all tables by their address, 0 if one is missing
    root: the address of the first table
    returns: the page in which the address lies
    """
    ...


class Tlb:
    """The last pages that were used."""

    def __init__(self, memory: dict[int, int], root: int, entries: int = 64) -> None:
        self.reads = 0
        ...

    def translate(self, address: int, write: bool = False) -> int:
        """returns: the address in the real memory"""
        ...

    def flush(self) -> None:
        ...
