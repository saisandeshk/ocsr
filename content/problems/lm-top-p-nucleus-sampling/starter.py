import numpy as np


def top_p_filter(probs: np.ndarray, p: float) -> np.ndarray:
    """The most likely tokens that together reach the share p, scaled to 1.
    All others get 0.

    probs: (V,). Returns (V,).
    """
    ...
