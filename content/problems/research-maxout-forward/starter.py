import numpy as np


def maxout_forward(x: np.ndarray, W: np.ndarray, b: np.ndarray, k: int) -> np.ndarray:
    """The largest of k lines for each unit.

    x: (N, D). W: (out * k, D). b: (out * k,). Returns (N, out).
    """
    ...


def maxout_backward(
    x: np.ndarray, W: np.ndarray, b: np.ndarray, k: int, grad: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The gradients for x (N, D), W (out * k, D) and b (out * k,),
    from the one for the outputs, grad: (N, out)."""
    ...
