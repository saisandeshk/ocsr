from itertools import combinations


def candidates(frequent: list[tuple]) -> list[tuple]:
    """The sets with one item more of which every part is frequent,
    in ascending order."""
    ...


def frequent_sets(baskets: list[list], min_count: int) -> dict[tuple, int]:
    """Every set that is in at least min_count baskets, and in how many."""
    ...
