import numpy as np


def gradient_sizes(weights: list[np.ndarray], x: np.ndarray) -> np.ndarray:
    """The lengths of the gradients at h_0, ..., h_L, (L + 1,),
    for the sum of the outputs.
    weights: L matrices, (D_l, D_{l-1}), x: (D_0,)."""
    ...
