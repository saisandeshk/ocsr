from collections.abc import Hashable, Iterable
from math import inf


class Node:
    def __init__(self, weight: float = -inf, name: Hashable = None):
        self.weight, self.name = weight, name
        self.left: Node | None = None
        self.right: Node | None = None
        self.parent: Node | None = None
        self.flipped = False
        self.heaviest = self


def splay(x: Node) -> None:
    """Brings x to the top of its binary tree. The order in the tree stays."""
    ...


def path(a: Node, b: Node) -> Node | None:
    """Makes a line of exactly the nodes on the way from a to b, a first.
    returns: the top of its binary tree, or None if there is no way"""
    ...


def link(a: Node, b: Node) -> None:
    """Joins two trees of the forest: a and b become neighbors."""
    ...


def cut(a: Node, b: Node) -> None:
    """Separates two neighbors."""
    ...


def cheapest(n: int, offers: Iterable[tuple[int, int, float]]) -> list[float]:
    """n: the number of towns, which are called 0 to n - 1
    offers: cables as (town, town, price)
    returns: after each offer, the price of the cheapest network"""
    ...


# Ready to use:


def is_top(x: Node) -> bool:
    """returns: whether x is the top of its binary tree"""
    p = x.parent
    return p is None or (p.left is not x and p.right is not x)


def push(x: Node) -> None:
    """If x is flipped, swaps its two sides and passes the rest of the work on."""
    if x.flipped:
        x.left, x.right, x.flipped = x.right, x.left, False
        for child in (x.left, x.right):
            if child:
                child.flipped = not child.flipped


def pull(x: Node) -> None:
    """Computes x.heaviest again from the two children."""
    x.heaviest = x
    for child in (x.left, x.right):
        if child and child.heaviest.weight > x.heaviest.weight:
            x.heaviest = child.heaviest


def rotate(x: Node) -> None:
    """Lifts x above its parent in the same binary tree. Neither may be flipped."""
    p, above = x.parent, x.parent.parent
    if not is_top(p):
        if above.left is p:
            above.left = x
        else:
            above.right = x
    if p.left is x:
        p.left, x.right, moved = x.right, p, x.right
    else:
        p.right, x.left, moved = x.left, p, x.left
    if moved:
        moved.parent = p
    p.parent, x.parent = x, above
    pull(p)
    pull(x)


def walk(top: Node) -> list[Node]:
    """returns: the nodes of a binary tree from left to right"""
    found, above, x = [], [], top
    while above or x:
        while x:
            push(x)
            above.append(x)
            x = x.left
        x = above.pop()
        found.append(x)
        x = x.right
    return found
