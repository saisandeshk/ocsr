import numpy as np


def fold_batchnorm(
    W: np.ndarray,
    b: np.ndarray,
    gamma: np.ndarray,
    beta: np.ndarray,
    mean: np.ndarray,
    var: np.ndarray,
    eps: float = 1e-5,
) -> tuple[np.ndarray, np.ndarray]:
    """Weights and bias that do the work of the layer and its batch norm.

    W (out, ...), all others (out,).
    """
    scale = gamma / np.sqrt(var + eps)
    return W * scale.reshape(-1, *[1] * (W.ndim - 1)), scale * (b - mean) + beta


def fold_network(layers: list[tuple]) -> list[tuple]:
    """The same network without the batch norms that follow a linear layer
    or a convolution."""
    folded = []
    for layer in layers:
        if layer[0] == "batchnorm" and folded and folded[-1][0] in ("linear", "conv"):
            kind, W, b = folded[-1]
            folded[-1] = kind, *fold_batchnorm(W, b, *layer[1:])
        else:
            folded.append(layer)
    return folded
