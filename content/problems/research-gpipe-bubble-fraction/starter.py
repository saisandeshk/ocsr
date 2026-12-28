import numpy as np


def finish_times(seconds: list[float], micro: int) -> np.ndarray:
    """When each stage is done with each micro-batch, (p, m), in seconds from the start.

    seconds: what each of the p stages needs for one micro-batch.
    micro: the number m of micro-batches.
    """
    ...


def bubble(seconds: list[float], micro: int) -> float:
    """The share of their time, from 0 to 1, in which the GPUs are idle."""
    ...
