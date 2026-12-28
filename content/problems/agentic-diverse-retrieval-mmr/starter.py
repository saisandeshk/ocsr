import numpy as np


def mmr_select(
    query: list[float], docs: list[list[float]], k: int, lam: float
) -> list[int]:
    """The indices of k documents that fit the query (d,) and differ from each other.

    docs (n, d).
    """
    ...
