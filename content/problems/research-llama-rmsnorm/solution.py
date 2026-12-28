import numpy as np


def forward(x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Each vector of x, (..., d), brought to size 1 and multiplied with gamma, (d,)."""
    return gamma * x / size(x, eps)


def size(x: np.ndarray, eps: float) -> np.ndarray:
    return np.sqrt(np.mean(x**2, axis=-1, keepdims=True) + eps)


def backward(
    grad_y: np.ndarray, x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for x, (..., d), and for gamma, (d,),
    from that of the output, (..., d)."""
    r, d = size(x, eps), x.shape[-1]
    g = grad_y * gamma
    along = np.sum(g * x, axis=-1, keepdims=True) / (d * r**2)
    grad_gamma = (grad_y * x / r).reshape(-1, d).sum(axis=0)
    return (g - along * x) / r, grad_gamma
