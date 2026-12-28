import numpy as np

Ranks = list[np.ndarray]


def broadcast(arrays: Ranks, root: int) -> Ranks:
    """Everyone gets the array of rank root."""
    return [arrays[root].copy() for _ in arrays]


def scatter(arrays: Ranks, root: int) -> Ranks:
    """Rank r gets piece r of the array of rank root."""
    return [piece.copy() for piece in np.split(arrays[root], len(arrays))]


def all_gather(arrays: Ranks) -> Ranks:
    """Everyone gets the arrays of all ranks, one after the other."""
    return [np.concatenate(arrays) for _ in arrays]


def all_reduce(arrays: Ranks) -> Ranks:
    """Everyone gets the sum of all arrays."""
    return broadcast([sum(arrays)] * len(arrays), root=0)


def reduce_scatter(arrays: Ranks) -> Ranks:
    """Rank r gets piece r of the sum of all arrays."""
    return scatter([sum(arrays)] * len(arrays), root=0)


def all_to_all(arrays: Ranks) -> Ranks:
    """Rank r gets piece r of the array of every rank, one after the other."""
    pieces = [np.split(array, len(arrays)) for array in arrays]
    return [np.concatenate(for_one) for for_one in zip(*pieces)]
