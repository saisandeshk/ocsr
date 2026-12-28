import numpy as np


def lines(x: np.ndarray, W: np.ndarray, b: np.ndarray, k: int) -> np.ndarray:
    """The values of all lines, (N, out, k)."""
    return (x @ W.T + b).reshape(len(x), -1, k)


def maxout_forward(x: np.ndarray, W: np.ndarray, b: np.ndarray, k: int) -> np.ndarray:
    """The largest of k lines for each unit.

    x: (N, D). W: (out * k, D). b: (out * k,). Returns (N, out).
    """
    return lines(x, W, b, k).max(axis=2)


def maxout_backward(
    x: np.ndarray, W: np.ndarray, b: np.ndarray, k: int, grad: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The gradients for x (N, D), W (out * k, D) and b (out * k,),
    from the one for the outputs, grad: (N, out)."""
    z = lines(x, W, b, k)
    grad_z = np.zeros(z.shape)
    np.put_along_axis(grad_z, z.argmax(axis=2)[..., None], grad[..., None], axis=2)
    grad_z = grad_z.reshape(len(x), -1)
    return grad_z @ W, grad_z.T @ x, grad_z.sum(axis=0)
