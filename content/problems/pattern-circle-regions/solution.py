from collections.abc import Callable

Line = tuple[int, int]


def cross(a: Line, b: Line) -> bool:
    """Whether two lines between numbered points of a circle cross inside it."""
    if set(a) & set(b):
        return False
    low, high = sorted(a)
    return (low < b[0] < high) != (low < b[1] < high)


def regions(lines: list[Line]) -> int:
    """The number of regions into which these lines cut the disk."""
    count = 1
    for i, line in enumerate(lines):
        count += 1 + sum(cross(line, earlier) for earlier in lines[:i])
    return count


def first_break(
    guess: Callable[[int], int], truth: Callable[[int], int], limit: int
) -> int | None:
    """The smallest n from 1 to limit for which the two differ, or None."""
    return next((n for n in range(1, limit + 1) if guess(n) != truth(n)), None)
