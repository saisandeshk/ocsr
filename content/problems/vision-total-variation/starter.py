import numpy as np


def total_variation(x: np.ndarray) -> float:
    """The sum of all absolute differences between neighbors in a picture, (H, W)."""
    ...


def tv_gradient(x: np.ndarray, eps: float = 0.01) -> np.ndarray:
    """The gradient, (H, W), of the sum of sqrt(d^2 + eps^2) over all differences d
    between neighbors."""
    ...


def denoise(noisy: np.ndarray, weight: float, steps: int, lr: float) -> np.ndarray:
    """A picture, (H, W), that is close to the noisy one and has little up and down."""
    ...
