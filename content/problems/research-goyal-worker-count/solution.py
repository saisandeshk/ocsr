import numpy as np


def workers_needed(batch: int, per_worker: int) -> int:
    """How many workers it takes for a batch, if each has room
    for `per_worker` examples."""
    return -(-batch // per_worker)


def worker_batches(
    n: int, batch: int, per_worker: int, worker: int, epoch: int, seed: int
) -> list[np.ndarray]:
    """The row numbers that a worker (0 for the first) reads in an epoch over n rows,
    one array for each step."""
    order = np.random.default_rng([seed, epoch]).permutation(n)
    first = worker * per_worker
    return [
        order[s : s + batch][first : first + per_worker]
        for s in range(0, n - batch + 1, batch)
    ]
