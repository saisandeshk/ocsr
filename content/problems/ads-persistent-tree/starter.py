import random
from typing import NamedTuple


class Node(NamedTuple):
    count: int
    left: "Node | None" = None
    right: "Node | None" = None


def insert(node: Node | None, lo: int, hi: int, value: int) -> Node:
    """
    node: the root of a tree for the interval [lo, hi), None for an empty tree
    returns: the root of a new tree with one more value. The old one is not changed
    """
    ...


def kth(old: Node | None, new: Node, lo: int, hi: int, k: int) -> int:
    """returns: the k-th smallest value that is in new and not yet in old"""
    ...


class Ranges:
    """Answers questions about the order of the values in any part of a list."""

    def __init__(self, values: list[float]) -> None:
        ...

    def kth(self, i: int, j: int, k: int) -> float:
        """returns: the k-th smallest of values[i:j], for k = 0 the smallest"""
        ...

    def below(self, i: int, j: int, x: float) -> int:
        """returns: how many of values[i:j] are smaller than x"""
        ...
