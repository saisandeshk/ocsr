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
    ...


def fold_network(layers: list[tuple]) -> list[tuple]:
    """The same network without the batch norms that follow a linear layer
    or a convolution."""
    ...
