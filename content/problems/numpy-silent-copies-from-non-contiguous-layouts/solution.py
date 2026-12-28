import math


def collapse(shape: tuple, strides: tuple) -> tuple[tuple, tuple]:
    """The same memory with as few axes as possible:
    neighbors that lie one behind the other are joined."""
    joined = []
    for n, step in zip(shape, strides, strict=True):
        if n == 1:
            continue
        if joined and joined[-1][1] == n * step:
            joined[-1] = (joined[-1][0] * n, step)
        else:
            joined.append((n, step))
    return tuple(n for n, _ in joined), tuple(step for _, step in joined)


def view_strides(shape: tuple, strides: tuple, new_shape: tuple) -> tuple | None:
    """The strides with which the same memory has the new shape,
    or None if only a copy can have it."""
    pieces = list(zip(*collapse(shape, strides), strict=True)) or [(1, 0)]
    left, step = pieces.pop()
    result = []
    for n in reversed(new_shape):
        if left == 1 and n > 1:
            left, step = pieces.pop()
        if left % n:
            return None
        result.append(step)
        left, step = left // n, step * n
    return tuple(reversed(result))
