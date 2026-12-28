import numpy as np


def reach(W: np.ndarray, states: np.ndarray, grad: np.ndarray) -> np.ndarray:
    """The length of the gradient at the last state, one step before it,
    and so on, (T,).

    W: (n, n). states: (T, n), the states h_t. grad: (n,), the gradient at the last one.
    """
    lengths = [np.linalg.norm(grad)]
    for h in states[:0:-1]:
        grad = W.T @ ((1 - h**2) * grad)
        lengths.append(np.linalg.norm(grad))
    return np.array(lengths)


def memory(lengths: np.ndarray, share: float = 0.01) -> int | None:
    """The first number of steps after which less than this share of the first
    length is left."""
    small = np.flatnonzero(lengths < share * lengths[0])
    return int(small[0]) if len(small) else None


def clipped(grad: np.ndarray, limit: float) -> np.ndarray:
    """The gradient, shortened to the length `limit` if it is longer."""
    length = np.linalg.norm(grad)
    return grad * (limit / length) if length > limit else grad
