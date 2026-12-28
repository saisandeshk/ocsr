import numpy as np


def forward_fill(x: np.ndarray, limit: int | None = None) -> np.ndarray:
    """Each nan replaced by the last number before it, carried on at most limit places.

    x: (N,). Returns (N,).
    """
    places = np.arange(len(x))
    # Indexes grow, so the largest one so far is the last place with a number.
    last = np.maximum.accumulate(np.where(np.isnan(x), 0, places))
    filled = x[last]
    return filled if limit is None else np.where(places - last > limit, np.nan, filled)
