from typing import NamedTuple


class Rope(NamedTuple):
    length: int
    height: int
    left: "Rope | None"
    right: "Rope | None"
    text: str

    def __repr__(self) -> str:
        return f"<rope of {self.length} letters, height {self.height}>"


def read(rope: Rope | None, start: int, stop: int) -> str:
    if rope is None or start >= stop:
        return ""
    if rope.height == 0:
        return rope.text[start:stop]
    middle = rope.left.length
    first = read(rope.left, start, min(stop, middle))
    return first + read(rope.right, max(start - middle, 0), stop - middle)


def balanced(left: Rope, right: Rope) -> Rope:
    """returns: a balanced node, if the heights of the two differ by at most 2"""
    if right.height > left.height + 1:
        inner, outer = right.left, right.right
        if inner.height > outer.height:
            return node(node(left, inner.left), node(inner.right, outer))
        return node(node(left, inner), outer)
    if left.height > right.height + 1:
        outer, inner = left.left, left.right
        if inner.height > outer.height:
            return node(node(outer, inner.left), node(inner.right, right))
        return node(outer, node(inner, right))
    return node(left, right)


def join(a: Rope | None, b: Rope | None) -> Rope | None:
    if a is None or b is None:
        return a or b
    if a.height > b.height + 1:
        return balanced(a.left, join(a.right, b))
    if b.height > a.height + 1:
        return balanced(join(a, b.left), b.right)
    return node(a, b)


def split(rope: Rope | None, i: int) -> tuple[Rope | None, Rope | None]:
    if rope is None or i == 0:
        return None, rope
    if i == rope.length:
        return rope, None
    if rope.height == 0:
        return leaf(rope.text[:i]), leaf(rope.text[i:])
    middle = rope.left.length
    if i <= middle:
        first, second = split(rope.left, i)
        return first, join(second, rope.right)
    first, second = split(rope.right, i - middle)
    return join(rope.left, first), second


def repeat(rope: Rope | None, times: int) -> Rope | None:
    result = None
    while times:
        if times % 2:
            result = join(result, rope)
        rope = join(rope, rope)
        times //= 2
    return result


def leaf(text: str) -> Rope:
    return Rope(len(text), 0, None, None, text)


def node(left: Rope, right: Rope) -> Rope:
    height = 1 + max(left.height, right.height)
    return Rope(left.length + right.length, height, left, right, "")
