import numpy as np


def loss_and_slope(
    w: np.ndarray, A: np.ndarray, B: np.ndarray, y: np.ndarray
) -> tuple[float, np.ndarray]:
    """How badly the weights, (D,), explain the answers y, (N,),
    about the clips A and B, (N, T, D), and the slope, (D,)."""
    ...


def learn(
    A: np.ndarray, B: np.ndarray, y: np.ndarray, steps: int, lr: float
) -> np.ndarray:
    """The weights, (D,), of the reward of a step,
    learned from comparisons of whole clips."""
    ...
