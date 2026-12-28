import numpy as np


def glove_weight(x: np.ndarray, x_max: float, alpha: float) -> np.ndarray:
    """How much a count matters: (x / x_max) ** alpha, and 1 from x_max on.

    x and the result: any shape.
    """
    ...


def glove_loss(
    W: np.ndarray,
    W_tilde: np.ndarray,
    b: np.ndarray,
    b_tilde: np.ndarray,
    X: np.ndarray,
    x_max: float,
    alpha: float,
) -> float:
    """The weighted squared error over all pairs with a count.

    W, W_tilde: (V, d). b, b_tilde: (V,). X: (V, V).
    """
    ...
