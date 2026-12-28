import numpy as np


def sample_lambda(alpha: float, rng: np.random.Generator) -> float:
    """The share of the first image, drawn from a Beta distribution with alpha twice."""
    return float(rng.beta(alpha, alpha))


def mixup(
    x1: np.ndarray, y1: np.ndarray, x2: np.ndarray, y2: np.ndarray, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    """Two images and their one-hot labels, mixed with the shares lam and 1 - lam."""
    # Multiplied first: a difference of two 8-bit images would wrap around.
    return lam * x1 + (1 - lam) * x2, lam * y1 + (1 - lam) * y2
