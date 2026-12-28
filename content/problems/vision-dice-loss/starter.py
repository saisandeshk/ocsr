import numpy as np


def dice_coefficient(
    pred: np.ndarray, target: np.ndarray, eps: float = 1e-6
) -> np.ndarray:
    """How well prediction and target overlap in each picture, (N,).

    Both are (N, H, W).
    """
    ...


def dice_loss(pred: np.ndarray, target: np.ndarray, eps: float = 1e-6) -> float:
    """One minus the mean Dice coefficient of the pictures."""
    ...


def dice_loss_grad(
    pred: np.ndarray, target: np.ndarray, eps: float = 1e-6
) -> np.ndarray:
    """The gradient of the loss with respect to pred, with the same shape."""
    ...
