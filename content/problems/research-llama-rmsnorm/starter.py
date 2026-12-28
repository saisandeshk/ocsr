import numpy as np


def forward(x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Each vector of x, (..., d), brought to size 1 and multiplied with gamma, (d,)."""
    ...


def backward(
    grad_y: np.ndarray, x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for x, (..., d), and for gamma, (d,),
    from that of the output, (..., d)."""
    ...
