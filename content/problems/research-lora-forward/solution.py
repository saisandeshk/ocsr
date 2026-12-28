import numpy as np


def lora_forward(
    x: np.ndarray, W: np.ndarray, A: np.ndarray, B: np.ndarray, scale: float
) -> np.ndarray:
    """A frozen layer with one adapter.

    x: (N, in). W: (out, in). A: (r, in). B: (out, r). Result: (N, out).
    """
    return x @ W.T + scale * (x @ A.T @ B.T)


def lora_forward_many(
    x: np.ndarray,
    W: np.ndarray,
    As: np.ndarray,
    Bs: np.ndarray,
    scales: np.ndarray,
    which: np.ndarray,
) -> np.ndarray:
    """A frozen layer in which row i uses adapter which[i], and none for -1.

    x: (N, in). W: (out, in). As: (K, r, in). Bs: (K, out, r). scales: (K,).
    which: (N,). Result: (N, out).
    """
    z = np.einsum("nri,ni->nr", As[which], x)
    side = np.einsum("nor,nr->no", Bs[which], z)
    scale = np.where(which < 0, 0, scales[which])
    return x @ W.T + scale[:, None] * side
