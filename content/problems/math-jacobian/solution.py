import numpy as np


def layer(W: np.ndarray, b: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """y = tanh(W x + b), (M,), and its Jacobian with respect to x, (M, N).

    W: (M, N), b: (M,), x: (N,).
    """
    y = np.tanh(W @ x + b)
    return y, (1 - y**2)[:, None] * W


def network(
    layers: list[tuple[np.ndarray, np.ndarray]], x: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The output of the last layer, (K,), and its Jacobian with respect to x, (K, N).

    layers: pairs (W, b).
    """
    J = np.eye(len(x))
    for W, b in layers:
        x, step = layer(W, b, x)
        J = step @ J
    return x, J
