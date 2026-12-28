import numpy as np

Summary = tuple[np.ndarray, np.ndarray, np.ndarray]


def summary(X: np.ndarray) -> Summary:
    """Number, mean and sum of squared distances from the mean for each column
    of X, (N, D), without the gaps."""
    there = ~np.isnan(X)
    n = there.sum(axis=0)
    mean = np.where(there, X, 0.0).sum(axis=0) / np.maximum(n, 1)
    return n, mean, (np.where(there, X - mean, 0.0) ** 2).sum(axis=0)


def merge(a: Summary, b: Summary) -> Summary:
    """The summary of two pieces together."""
    (na, ma, sa), (nb, mb, sb) = a, b
    n, delta = na + nb, mb - ma
    share = nb / np.maximum(n, 1)
    return n, ma + delta * share, sa + sb + delta**2 * na * share


def spread(s: Summary) -> np.ndarray:
    """The standard deviation of each column, (D,),
    and nan where there are no values."""
    n, _, squares = s
    return np.where(n > 0, np.sqrt(squares / np.maximum(n, 1)), np.nan)
