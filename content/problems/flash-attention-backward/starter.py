import numpy as np


def flash_forward(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, block: int
) -> tuple[np.ndarray, np.ndarray]:
    """
    Q, K: shape (N, d). V: shape (N, v)
    returns: the output, (N, v), and the logarithm of the sum of e^score, (N,)
    """
    ...


def flash_backward(
    Q: np.ndarray,
    K: np.ndarray,
    V: np.ndarray,
    O: np.ndarray,
    L: np.ndarray,
    dO: np.ndarray,
    block: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    O, L: what flash_forward has returned
    dO: shape (N, v), the gradient of the loss at O
    returns: the gradients of the loss at Q, K and V
    """
    ...
