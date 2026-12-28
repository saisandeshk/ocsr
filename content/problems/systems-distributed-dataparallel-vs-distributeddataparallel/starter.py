import numpy as np


def local_gradient(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The gradient of the mean squared error over the examples of one GPU, (D,).

    w: (D,). X: (n, D). y: (n,). Without examples it is 0.
    """
    ...


def parallel_step(
    weights: list[np.ndarray], parts: list[tuple[np.ndarray, np.ndarray]], lr: float
) -> list[np.ndarray]:
    """The weights of each GPU after one step with the gradient over all examples.

    weights: (D,) for each GPU.
    parts: the pair (X, y) of each GPU, with (n, D) and (n,). n may differ.
    """
    ...
