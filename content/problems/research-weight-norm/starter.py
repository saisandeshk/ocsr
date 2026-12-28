import numpy as np


def weight_norm(v: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Weights whose row i has the direction of v[i] and the length g[i].

    v: (out, in). g: (out,). Returns (out, in).
    """
    ...


def weight_norm_grads(
    v: np.ndarray, g: np.ndarray, grad_w: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for v, (out, in), and for g, (out,),
    from the one for the weights, (out, in)."""
    ...
