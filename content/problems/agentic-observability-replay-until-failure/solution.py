from collections.abc import Callable


def turning_point(n: int, retry: Callable[[int], bool], tries: int) -> int:
    """The first step after which the run could not be saved any more,
    found by halving."""
    saved, lost = 0, n
    while lost - saved > 1:
        middle = (saved + lost) // 2
        if any(retry(middle) for _ in range(tries)):
            saved = middle
        else:
            lost = middle
    return lost
