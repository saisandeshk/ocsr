import numpy as np


def worker_rngs(seed: int, workers: int) -> list[np.random.Generator]:
    """A generator for each worker, that has nothing to do with those of the others."""
    return [
        np.random.default_rng(child)
        for child in np.random.SeedSequence(seed).spawn(workers)
    ]


def shard(seed: int, epoch: int, n: int, worker: int, workers: int) -> np.ndarray:
    """The numbers of the examples, out of n, that a worker has to load
    in an epoch, in order."""
    return np.random.default_rng([seed, epoch]).permutation(n)[worker::workers]
