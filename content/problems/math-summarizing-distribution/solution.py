import numpy as np


def profile(x: np.ndarray) -> dict[str, int | float]:
    """missing, mean, median, top, top_count and far for a column of floats, shape (N,),
    with nan for a gap."""
    there = x[~np.isnan(x)]
    values, counts = np.unique(there, return_counts=True)
    top = np.argmax(counts)
    q1, q3 = np.quantile(there, [0.25, 0.75])
    reach = 3 * (q3 - q1)
    return {
        "missing": len(x) - len(there),
        "mean": round(float(there.mean()), 1),
        "median": round(float(np.median(there)), 1),
        "top": float(values[top]),
        "top_count": int(counts[top]),
        "far": int(np.sum((there < q1 - reach) | (there > q3 + reach))),
    }
