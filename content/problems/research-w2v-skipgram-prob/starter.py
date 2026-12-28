import numpy as np


def loss_and_gradients(
    v: np.ndarray, U: np.ndarray, o: int
) -> tuple[float, np.ndarray, np.ndarray]:
    """The loss for a word with the vector v and its neighbor o,
    and the derivatives with respect to v and U.

    v: (d,). U: (V, d), a vector for each word as a neighbor.
    """
    ...
