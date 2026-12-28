import numpy as np


def fake_round(x: np.ndarray, scale: float, levels: int = 7) -> np.ndarray:
    """The nearest multiples of scale, from -levels * scale
    to levels * scale, as floats."""
    ...


def fake_round_backward(
    grad: np.ndarray, x: np.ndarray, scale: float, levels: int = 7
) -> np.ndarray:
    """The gradient with respect to x: grad inside of the range,
    and 0 where x was cut off."""
    ...


def train(
    w: np.ndarray, X: np.ndarray, y: np.ndarray, scale: float, lr: float, steps: int
) -> np.ndarray:
    """The best rounded weights of a linear model that is trained on with the rounding
    in place. w: (D,). X: (N, D)."""
    ...
