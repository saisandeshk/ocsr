import numpy as np


def quantize(z: np.ndarray, codebook: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The numbers, (N,), of the entries of the codebook, (K, D),
    that are nearest to z, (N, D), and the entries, (N, D)."""
    ...


def gradients(
    z: np.ndarray,
    codebook: np.ndarray,
    idx: np.ndarray,
    grad_e: np.ndarray,
    beta: float = 0.25,
) -> tuple[np.ndarray, np.ndarray]:
    """The slopes of the whole loss in z, (N, D), and in the codebook, (K, D),
    if grad_e, (N, D), comes from the decoder."""
    ...
