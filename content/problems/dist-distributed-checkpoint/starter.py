import numpy as np

from _load import load_solution

partition_bounds = load_solution("research-zero-partition-bounds").partition_bounds


def read_plan(total: int, old: int, new: int, rank: int) -> list[tuple[int, int, int]]:
    """What a new rank has to read, as (old_rank, start, stop) with places in the file
    of the old rank.

    total: how many numbers there are.
    old, new: over how many ranks they were and will be spread.
    """
    ...


def load_shard(files: list[np.ndarray], new: int, rank: int) -> np.ndarray:
    """The numbers of a new rank, read from the files of the old ranks."""
    ...
