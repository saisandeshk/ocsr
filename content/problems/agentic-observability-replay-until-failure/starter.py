from collections.abc import Callable


def turning_point(n: int, retry: Callable[[int], bool], tries: int) -> int:
    """The first step after which the run could not be saved any more,
    found by halving."""
    ...
