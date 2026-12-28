import numpy as np


def row_shard(B: np.ndarray, world: int) -> list[np.ndarray]:
    """The rows of B for each GPU. B: (m, d). Each part: (m / world, d)."""
    return np.split(B, world, axis=0)


def allreduce_sum(parts: list[np.ndarray]) -> np.ndarray:
    """The sum of what the GPUs have. All parts have the same shape."""
    return sum(np.asarray(part) for part in parts)


def parallel_mlp(
    X: np.ndarray, A_shards: list[np.ndarray], B_shards: list[np.ndarray]
) -> np.ndarray:
    """relu(X A) B, (n, d), with a single exchange between the GPUs.

    X: (n, d), on every GPU. A_shards: the columns of A, (d, m / world).
    B_shards: the rows of B, (m / world, d).
    """
    return allreduce_sum([np.maximum(X @ A, 0) @ B for A, B in zip(A_shards, B_shards)])
