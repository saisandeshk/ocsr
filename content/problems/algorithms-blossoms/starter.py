def odd_parts(near: list[list[int]], out: set[int]) -> int:
    """
    near: near[v] has the neighbors of v. out: the vertices that are taken away
    returns: how many of the connected parts that are left have an odd size
    """
    ...


def largest_matching(near: list[list[int]]) -> list[int | None]:
    """returns: the partner of each vertex, or None, with as many pairs as possible"""
    ...


def bottleneck(near: list[list[int]], partner: list[int | None]) -> set[int]:
    """
    partner: a largest matching
    returns: a set of vertices that proves that no matching has more pairs
    """
    ...
