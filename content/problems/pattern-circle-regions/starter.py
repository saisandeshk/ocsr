from collections.abc import Callable

Line = tuple[int, int]


def cross(a: Line, b: Line) -> bool:
    """Whether two lines between numbered points of a circle cross inside it."""
    ...


def regions(lines: list[Line]) -> int:
    """The number of regions into which these lines cut the disk."""
    ...


def first_break(
    guess: Callable[[int], int], truth: Callable[[int], int], limit: int
) -> int | None:
    """The smallest n from 1 to limit for which the two differ, or None."""
    ...
