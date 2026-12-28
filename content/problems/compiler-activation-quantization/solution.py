import numpy as np


def fake_round(x: np.ndarray, scale: float, levels: int = 7) -> np.ndarray:
    """The nearest multiples of scale, from -levels * scale
    to levels * scale, as floats."""
    return np.clip(np.rint(x / scale), -levels, levels) * scale


def fake_round_backward(
    grad: np.ndarray, x: np.ndarray, scale: float, levels: int = 7
) -> np.ndarray:
    """The gradient with respect to x: grad inside of the range,
    and 0 where x was cut off."""
    return np.where(np.abs(x) <= levels * scale, grad, 0.0)


def train(
    w: np.ndarray, X: np.ndarray, y: np.ndarray, scale: float, lr: float, steps: int
) -> np.ndarray:
    """The best rounded weights of a linear model that is trained on with the rounding
    in place. w: (D,). X: (N, D)."""
    best, least = w, np.inf
    for _ in range(steps + 1):
        v = fake_round(w, scale)
        wrong = X @ v - y
        if np.mean(wrong**2) < least:
            best, least = v, np.mean(wrong**2)
        w = w - lr * fake_round_backward(2 / len(y) * X.T @ wrong, w, scale)
    return best
