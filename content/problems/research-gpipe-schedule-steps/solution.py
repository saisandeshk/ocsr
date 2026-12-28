import numpy as np


def timeline(stages: int, micro: int) -> np.ndarray:
    """What each stage does at each time: b + 1 for the forward pass of micro-batch
    b, -(b + 1) for the backward pass.

    Returns whole numbers, (stages, units of time), with 0 where a stage is idle.
    """
    half = micro + stages - 1
    table = np.zeros((stages, 2 * half), dtype=int)
    numbers = np.arange(1, micro + 1)
    for s in range(stages):
        table[s, s : s + micro] = numbers
        back = half + stages - 1 - s
        table[s, back : back + micro] = -numbers
    return table


def kept(table: np.ndarray) -> np.ndarray:
    """How many micro-batches each stage has to keep in memory at each time,
    in the shape of the table."""
    freed = np.cumsum(table < 0, axis=1) - (
        table < 0
    )  # a backward pass still needs its own
    return np.cumsum(table > 0, axis=1) - freed
