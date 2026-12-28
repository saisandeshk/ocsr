import numpy as np


def group_index(head: int, n_heads: int, n_kv: int) -> int:
    """The group of a query head: neighbors belong together,
    and all groups have the same size."""
    return head // (n_heads // n_kv)


def pool_heads(weight: np.ndarray, n_heads: int, n_kv: int) -> np.ndarray:
    """The mean of the matrices of each group of heads.

    (d, n_heads * w) -> (d, n_kv * w).
    """
    d, columns = weight.shape
    groups = weight.reshape(d, n_kv, n_heads // n_kv, columns // n_heads)
    return groups.mean(axis=2).reshape(d, -1)
