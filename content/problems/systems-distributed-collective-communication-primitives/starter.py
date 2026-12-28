import numpy as np

Ranks = list[np.ndarray]


def broadcast(arrays: Ranks, root: int) -> Ranks:
    """Everyone gets the array of rank root."""
    ...


def scatter(arrays: Ranks, root: int) -> Ranks:
    """Rank r gets piece r of the array of rank root."""
    ...


def all_gather(arrays: Ranks) -> Ranks:
    """Everyone gets the arrays of all ranks, one after the other."""
    ...


def all_reduce(arrays: Ranks) -> Ranks:
    """Everyone gets the sum of all arrays."""
    ...


def reduce_scatter(arrays: Ranks) -> Ranks:
    """Rank r gets piece r of the sum of all arrays."""
    ...


def all_to_all(arrays: Ranks) -> Ranks:
    """Rank r gets piece r of the array of every rank, one after the other."""
    ...
