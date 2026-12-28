import numpy as np


def round_in_order(w: np.ndarray, H: np.ndarray, scale: float) -> np.ndarray:
    """The weights as multiples of scale, (D,),
    each rounded in turn and its error passed on to those after it.

    H: (D, D), the mean of x x^T over typical inputs.
    """
    w = w.copy()
    for i in range(len(w)):
        e = scale * np.rint(w[i] / scale) - w[i]
        column = np.linalg.inv(H[i:, i:])[:, 0]
        w[i:] += e * column / column[0]
    return w
