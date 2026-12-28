import numpy as np


def local_gradient(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The gradient of the mean squared error over the examples of one GPU, (D,).

    w: (D,). X: (n, D). y: (n,). Without examples it is 0.
    """
    if len(y) == 0:
        return np.zeros_like(w)
    return 2 / len(y) * X.T @ (X @ w - y)


def parallel_step(
    weights: list[np.ndarray], parts: list[tuple[np.ndarray, np.ndarray]], lr: float
) -> list[np.ndarray]:
    """The weights of each GPU after one step with the gradient over all examples.

    weights: (D,) for each GPU.
    parts: the pair (X, y) of each GPU, with (n, D) and (n,). n may differ.
    """
    counts = [len(y) for _, y in parts]
    sums = [n * local_gradient(w, X, y) for n, w, (X, y) in zip(counts, weights, parts)]
    gradient = sum(sums) / sum(counts)
    return [w - lr * gradient for w in weights]
