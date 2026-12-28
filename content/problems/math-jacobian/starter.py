import numpy as np


def layer(W: np.ndarray, b: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """y = tanh(W x + b), (M,), and its Jacobian with respect to x, (M, N).

    W: (M, N), b: (M,), x: (N,).
    """
    ...


def network(
    layers: list[tuple[np.ndarray, np.ndarray]], x: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The output of the last layer, (K,), and its Jacobian with respect to x, (K, N).

    layers: pairs (W, b).
    """
    ...
