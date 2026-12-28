import numpy as np


def workers_needed(batch: int, per_worker: int) -> int:
    """How many workers it takes for a batch, if each has room
    for `per_worker` examples."""
    ...


def worker_batches(
    n: int, batch: int, per_worker: int, worker: int, epoch: int, seed: int
) -> list[np.ndarray]:
    """The row numbers that a worker (0 for the first) reads in an epoch over n rows,
    one array for each step."""
    ...
