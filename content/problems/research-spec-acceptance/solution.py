import numpy as np


def acceptance_prob(p: float | np.ndarray, q: float | np.ndarray) -> float | np.ndarray:
    """The probability with which a drafted token is kept.

    p: its probability in the large model, q: in the small one.
    Two numbers, or two arrays (K,).
    """
    kept = np.minimum(1.0, np.divide(p, q))
    return float(kept) if np.ndim(kept) == 0 else kept
