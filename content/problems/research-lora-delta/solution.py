import numpy as np


def lora_delta(A: np.ndarray, B: np.ndarray, alpha: float, r: int) -> np.ndarray:
    """What an adapter adds to the weights.

    A: (r, in). B: (out, r). Result: (out, in).
    """
    return alpha / r * (B @ A)


def extract_lora(
    update: np.ndarray, r: int, alpha: float
) -> tuple[np.ndarray, np.ndarray]:
    """The adapter of rank r that comes closest to a matrix (out, in).

    Returns A (r, in) and B (out, r).
    """
    U, sigma, Vt = np.linalg.svd(update, full_matrices=False)
    half = np.sqrt(sigma[:r] * r / alpha)
    return half[:, None] * Vt[:r], U[:, :r] * half
