from collections.abc import Callable

Edge = Callable[[int, int], bool]


def reach(edge: Edge, n: int, u: int, v: int, k: int) -> tuple[bool, int]:
    """Whether at most 2**k steps lead from u to v, and how many such questions it took.

    The points are 0 … n - 1, and edge(a, b) says whether a leads to b.
    """
    ...


def connected(edge: Edge, n: int, u: int, v: int) -> tuple[bool, int]:
    """The same for a way of any length."""
    ...
