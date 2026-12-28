import numpy as np


def total_variation(x: np.ndarray) -> float:
    """The sum of all absolute differences between neighbors in a picture, (H, W)."""
    return float(np.abs(np.diff(x, axis=0)).sum() + np.abs(np.diff(x, axis=1)).sum())


def tv_gradient(x: np.ndarray, eps: float = 0.01) -> np.ndarray:
    """The gradient, (H, W), of the sum of sqrt(d^2 + eps^2) over all differences d
    between neighbors."""
    grad = np.zeros(x.shape)
    down, right = np.diff(x, axis=0), np.diff(x, axis=1)
    down, right = (d / np.sqrt(d**2 + eps**2) for d in (down, right))
    grad[1:] += down
    grad[:-1] -= down
    grad[:, 1:] += right
    grad[:, :-1] -= right
    return grad


def denoise(noisy: np.ndarray, weight: float, steps: int, lr: float) -> np.ndarray:
    """A picture, (H, W), that is close to the noisy one and has little up and down."""
    x = noisy
    for _ in range(steps):
        x = x - lr * (x - noisy + weight * tv_gradient(x))
    return x
