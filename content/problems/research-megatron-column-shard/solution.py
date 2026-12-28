import numpy as np


def column_shard(W: np.ndarray, world: int) -> list[np.ndarray]:
    """The columns of W for each GPU.

    W: (d_in, d_out). Each part: (d_in, d_out / world).
    """
    return np.split(W, world, axis=1)


def column_forward(X: np.ndarray, shards: list[np.ndarray]) -> list[np.ndarray]:
    """What each GPU computes, (n, d_out / world).

    X: (n, d_in), the same on all of them.
    """
    return [X @ W for W in shards]


def column_backward(
    X: np.ndarray, shards: list[np.ndarray], grads: list[np.ndarray]
) -> tuple[list[np.ndarray], np.ndarray]:
    """The gradient of each shard, and the gradient of X, (n, d_in),
    summed over the GPUs.

    grads: for each GPU the gradient of its output, (n, d_out / world).
    """
    return [X.T @ G for G in grads], sum(G @ W.T for G, W in zip(grads, shards))
