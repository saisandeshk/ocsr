import numpy as np


def quantize(z: np.ndarray, codebook: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The numbers, (N,), of the entries of the codebook, (K, D),
    that are nearest to z, (N, D), and the entries, (N, D)."""
    idx = ((z[:, None] - codebook) ** 2).sum(axis=2).argmin(axis=1)
    return idx, codebook[idx]


def gradients(
    z: np.ndarray,
    codebook: np.ndarray,
    idx: np.ndarray,
    grad_e: np.ndarray,
    beta: float = 0.25,
) -> tuple[np.ndarray, np.ndarray]:
    """The slopes of the whole loss in z, (N, D), and in the codebook, (K, D),
    if grad_e, (N, D), comes from the decoder."""
    pull = 2 * (z - codebook[idx]) / z.size
    grad_codebook = np.zeros(codebook.shape)
    np.add.at(grad_codebook, idx, -pull)
    return grad_e + beta * pull, grad_codebook
