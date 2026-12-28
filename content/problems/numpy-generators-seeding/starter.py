import numpy as np


def worker_rngs(seed: int, workers: int) -> list[np.random.Generator]:
    """A generator for each worker, that has nothing to do with those of the others."""
    ...


def shard(seed: int, epoch: int, n: int, worker: int, workers: int) -> np.ndarray:
    """The numbers of the examples, out of n, that a worker has to load
    in an epoch, in order."""
    ...
