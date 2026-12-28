import numpy as np


def bigram_net_loss(W: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> float:
    """The mean of -log p(ys | xs), where row x of W holds the scores
    for what comes after x."""
    ...


def bigram_net_gradient(W: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """The gradient of the loss for W. (V, V)."""
    ...


def train_bigram_net(
    xs: np.ndarray, ys: np.ndarray, V: int, steps: int, lr: float
) -> np.ndarray:
    """W after so many steps of gradient descent from zeros."""
    ...
