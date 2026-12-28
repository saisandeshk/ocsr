import numpy as np


def gram_schmidt(vectors: np.ndarray) -> np.ndarray:
    """Axes of length 1 at right angles, one for each row of the vectors.

    vectors and the result: (K, D).
    """
    axes = []
    for v in vectors:
        w = v.astype(float)
        for q in axes:
            w -= (q @ w) * q
        axes.append(w / np.linalg.norm(w))
    return np.array(axes)
