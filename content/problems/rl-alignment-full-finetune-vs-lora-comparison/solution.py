import numpy as np


def mixed_batch(
    x: np.ndarray,
    which: np.ndarray,
    W: np.ndarray,
    A: np.ndarray,
    B: np.ndarray,
    scale: np.ndarray,
) -> np.ndarray:
    """The results for rows that use different adapters, (N, out).

    x: (N, in). which: the adapter of each row, or -1 for none, (N,). W: (out, in).
    A: (K, r, in). B: (K, out, r). scale: (K,).
    """
    own = np.where(which >= 0, scale[which], 0.0)
    thin = np.einsum("nri,ni->nr", A[which], x)
    return x @ W.T + own[:, None] * np.einsum("nor,nr->no", B[which], thin)


def merged(
    k: int, W: np.ndarray, A: np.ndarray, B: np.ndarray, scale: np.ndarray
) -> np.ndarray:
    """The full matrix (out, in) of adapter k."""
    return W + scale[k] * B[k] @ A[k]


def rows_to_merge(shape: tuple[int, int], rank: int, rows: int) -> bool:
    """Whether merging an adapter takes fewer multiplications than using its thin
    matrices for so many rows."""
    out, into = shape
    return out * rank * into < rows * rank * (into + out)
