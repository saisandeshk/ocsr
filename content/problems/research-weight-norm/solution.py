import numpy as np


def weight_norm(v: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Weights whose row i has the direction of v[i] and the length g[i].

    v: (out, in). g: (out,). Returns (out, in).
    """
    return g[:, None] * v / np.linalg.norm(v, axis=1, keepdims=True)


def weight_norm_grads(
    v: np.ndarray, g: np.ndarray, grad_w: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for v, (out, in), and for g, (out,),
    from the one for the weights, (out, in)."""
    length = np.linalg.norm(v, axis=1, keepdims=True)
    unit = v / length
    grad_g = (grad_w * unit).sum(axis=1)
    grad_v = g[:, None] / length * (grad_w - grad_g[:, None] * unit)
    return grad_v, grad_g
