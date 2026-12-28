import numpy as np


def loss_and_gradients(
    v: np.ndarray, U: np.ndarray, o: int
) -> tuple[float, np.ndarray, np.ndarray]:
    """The loss for a word with the vector v and its neighbor o,
    and the derivatives with respect to v and U.

    v: (d,). U: (V, d), a vector for each word as a neighbor.
    """
    scores = U @ v
    logp = scores - np.logaddexp.reduce(scores)
    error = np.exp(logp)
    error[o] -= 1
    return float(-logp[o]), error @ U, np.outer(error, v)
