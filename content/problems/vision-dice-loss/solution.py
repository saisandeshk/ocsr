import numpy as np


def dice_coefficient(
    pred: np.ndarray, target: np.ndarray, eps: float = 1e-6
) -> np.ndarray:
    """How well prediction and target overlap in each picture, (N,).

    Both are (N, H, W).
    """
    A, B = _parts(pred, target, eps)
    return A / B


def dice_loss(pred: np.ndarray, target: np.ndarray, eps: float = 1e-6) -> float:
    """One minus the mean Dice coefficient of the pictures."""
    return float(1 - dice_coefficient(pred, target, eps).mean())


def dice_loss_grad(
    pred: np.ndarray, target: np.ndarray, eps: float = 1e-6
) -> np.ndarray:
    """The gradient of the loss with respect to pred, with the same shape."""
    A, B = (v.reshape(-1, *[1] * (pred.ndim - 1)) for v in _parts(pred, target, eps))
    return -(2 * target / B - A / B**2) / len(pred)


def _parts(pred, target, eps):
    p, t = pred.reshape(len(pred), -1), target.reshape(len(target), -1)
    return 2 * (p * t).sum(axis=1) + eps, p.sum(axis=1) + t.sum(axis=1) + eps
