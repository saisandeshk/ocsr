import numpy as np


def box(x: np.ndarray) -> dict:
    """Quartiles, the ends of the whiskers and the outliers of the values x, (N,)."""
    q1, median, q3 = np.percentile(x, [25, 50, 75])
    reach = 1.5 * (q3 - q1)
    out = (x < q1 - reach) | (x > q3 + reach)
    return {
        "q1": float(q1),
        "median": float(median),
        "q3": float(q3),
        "low": float(x[~out].min()),
        "high": float(x[~out].max()),
        "outliers": np.sort(x[out]),
    }
