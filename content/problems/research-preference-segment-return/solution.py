import numpy as np


def loss_and_slope(
    w: np.ndarray, A: np.ndarray, B: np.ndarray, y: np.ndarray
) -> tuple[float, np.ndarray]:
    """How badly the weights, (D,), explain the answers y, (N,),
    about the clips A and B, (N, T, D), and the slope, (D,)."""
    d = (A - B).sum(axis=1)
    z = d @ w
    loss = np.mean(y * np.logaddexp(0, -z) + (1 - y) * np.logaddexp(0, z))
    p = np.exp(-np.logaddexp(0, -z))
    return float(loss), (p - y) @ d / len(y)


def learn(
    A: np.ndarray, B: np.ndarray, y: np.ndarray, steps: int, lr: float
) -> np.ndarray:
    """The weights, (D,), of the reward of a step,
    learned from comparisons of whole clips."""
    w = np.zeros(A.shape[2])
    for _ in range(steps):
        w = w - lr * loss_and_slope(w, A, B, y)[1]
    return w
