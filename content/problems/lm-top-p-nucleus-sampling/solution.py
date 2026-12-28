import numpy as np


def top_p_filter(probs: np.ndarray, p: float) -> np.ndarray:
    """The most likely tokens that together reach the share p, scaled to 1.
    All others get 0.

    probs: (V,). Returns (V,).
    """
    order = np.argsort(-probs, kind="stable")
    sums = np.cumsum(probs[order])
    # The first sum that reaches p. Rounding may have left it a hair below.
    kept = order[: np.searchsorted(sums, p - 1e-9) + 1]
    out = np.zeros(len(probs))
    out[kept] = probs[kept]
    return out / out.sum()
