from collections.abc import Callable

Edge = Callable[[int, int], bool]


def reach(edge: Edge, n: int, u: int, v: int, k: int) -> tuple[bool, int]:
    """Whether at most 2**k steps lead from u to v, and how many such questions it took.

    The points are 0 … n - 1, and edge(a, b) says whether a leads to b.
    """
    if k == 0:
        return u == v or bool(edge(u, v)), 1
    calls = 1
    for middle in range(n):
        left, more = reach(edge, n, u, middle, k - 1)
        calls += more
        if left:
            right, more = reach(edge, n, middle, v, k - 1)
            calls += more
            if right:
                return True, calls
    return False, calls


def connected(edge: Edge, n: int, u: int, v: int) -> tuple[bool, int]:
    """The same for a way of any length."""
    k = 0
    while 2**k < n - 1:
        k += 1
    return reach(edge, n, u, v, k)
