import numpy as np


def timeline(stages: int, micro: int) -> np.ndarray:
    """What each stage does at each time: b + 1 for the forward pass of micro-batch
    b, -(b + 1) for the backward pass.

    Returns whole numbers, (stages, units of time), with 0 where a stage is idle.
    """
    ...


def kept(table: np.ndarray) -> np.ndarray:
    """How many micro-batches each stage has to keep in memory at each time,
    in the shape of the table."""
    ...
