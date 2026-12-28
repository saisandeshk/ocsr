import numpy as np


def matmul_from_scratch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The product of two matrices. a: (M, K). b: (K, N). Returns (M, N)."""
    if a.shape[1] != b.shape[0]:
        raise ValueError(
            f"{a.shape} and {b.shape} do not fit: the inner lengths differ"
        )
    out = np.zeros((a.shape[0], b.shape[1]), dtype=np.result_type(a, b))
    for i, row in enumerate(a):
        for j, column in enumerate(b.T):
            out[i, j] = np.sum(row * column)
    return out


def one_map(maps: list[np.ndarray]) -> np.ndarray:
    """The matrix that does the same as all of these, one after the other.

    The first one is applied first.
    """
    result, *others = maps
    for m in others:
        result = matmul_from_scratch(m, result)
    return result
