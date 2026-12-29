import random
from bisect import bisect_left
from typing import NamedTuple


class Node(NamedTuple):
    count: int
    left: "Node | None" = None
    right: "Node | None" = None


EMPTY = Node(0)


def insert(node: Node | None, lo: int, hi: int, value: int) -> Node:
    count, left, right = node or EMPTY
    if hi - lo > 1:
        mid = (lo + hi) // 2
        if value < mid:
            left = insert(left, lo, mid, value)
        else:
            right = insert(right, mid, hi, value)
    return Node(count + 1, left, right)


def kth(old: Node | None, new: Node, lo: int, hi: int, k: int) -> int:
    while hi - lo > 1:
        old = old or EMPTY
        mid = (lo + hi) // 2
        added = (new.left or EMPTY).count - (old.left or EMPTY).count
        if k < added:
            old, new, hi = old.left, new.left, mid
        else:
            old, new, lo, k = old.right, new.right, mid, k - added
    return lo


class Ranges:
    def __init__(self, values: list[float]) -> None:
        self.sorted = sorted(set(values))
        self.versions: list[Node | None] = [None]
        place = {value: i for i, value in enumerate(self.sorted)}
        for value in values:
            last = self.versions[-1]
            self.versions.append(insert(last, 0, len(place), place[value]))

    def kth(self, i: int, j: int, k: int) -> float:
        old, new = self.versions[i], self.versions[j]
        return self.sorted[kth(old, new, 0, len(self.sorted), k)]

    def below(self, i: int, j: int, x: float) -> int:
        end = bisect_left(self.sorted, x)
        old, new = self.versions[i], self.versions[j]
        return self._smaller(new, end) - self._smaller(old, end)

    def _smaller(self, node: Node | None, end: int) -> int:
        """returns: how many values of this version have a place before end"""
        lo, hi, total = 0, len(self.sorted), 0
        if end == hi:
            return node.count if node else 0
        while node and hi - lo > 1:
            mid = (lo + hi) // 2
            if end < mid:
                node, hi = node.left, mid
            else:
                total += (node.left or EMPTY).count
                node, lo = node.right, mid
        return total
