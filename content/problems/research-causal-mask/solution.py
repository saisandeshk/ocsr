import numpy as np


def causal_mask(n: int, start: int = 0) -> np.ndarray:
    """Which keys each query may see, for the queries from position start on.

    Booleans, (n - start, n).
    """
    queries = np.arange(start, n)[:, None]
    keys = np.arange(n)
    return keys <= queries
