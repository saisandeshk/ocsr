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
    above = [x]
    while not is_top(above[-1]):
        above.append(above[-1].parent)
    for y in reversed(above):
        push(y)
    while not is_top(x):
        p = x.parent
        if not is_top(p):
            same_side = (p.left is x) == (p.parent.left is p)
            rotate(p if same_side else x)
        rotate(x)


def expose(x: Node) -> None:
    """Makes a line from the root of the tree to x, and x the top of all."""
    below, y = None, x
    while y:
        splay(y)
        y.right = below
        pull(y)
        below, y = y, y.parent
    splay(x)


def make_root(x: Node) -> None:
    """Turns the tree around, so that x is its root and alone at the left end."""
    expose(x)
    x.flipped = True
    push(x)


def path(a: Node, b: Node) -> Node | None:
    make_root(a)
    expose(b)
    return b if a is b or a.parent else None


def link(a: Node, b: Node) -> None:
    make_root(a)
    a.parent = b


def cut(a: Node, b: Node) -> None:
    path(a, b)
    b.left = a.parent = None
    pull(b)


def cheapest(n: int, offers: Iterable[tuple[int, int, float]]) -> list[float]:
    towns = [Node(name=i) for i in range(n)]
    total, totals = 0, []
    for a, b, price in offers:
        way = path(towns[a], towns[b])
        worst = way.heaviest if way else None
        if worst is None or price < worst.weight:
            if worst:
                for town in worst.name:
                    cut(worst, towns[town])
                total -= worst.weight
            cable = Node(price, (a, b))
            link(cable, towns[a])
            link(cable, towns[b])
            total += price
        totals.append(total)
    return totals


def is_top(x: Node) -> bool:
    p = x.parent
    return p is None or (p.left is not x and p.right is not x)


def push(x: Node) -> None:
    if x.flipped:
        x.left, x.right, x.flipped = x.right, x.left, False
        for child in (x.left, x.right):
            if child:
                child.flipped = not child.flipped


def pull(x: Node) -> None:
    x.heaviest = x
    for child in (x.left, x.right):
        if child and child.heaviest.weight > x.heaviest.weight:
            x.heaviest = child.heaviest


def rotate(x: Node) -> None:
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
