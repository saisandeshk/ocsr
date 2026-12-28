import numpy as np


def importance_mean(
    values: np.ndarray, log_p: np.ndarray, log_q: np.ndarray
) -> tuple[float, float]:
    """The mean of the values under p, from points drawn from q, and its standard error.

    All (N,).
    """
    z = np.exp(log_p - log_q) * values
    return float(z.mean()), float(z.std(ddof=1) / np.sqrt(len(z)))


def effective_number(log_p: np.ndarray, log_q: np.ndarray) -> float:
    """How many equally weighted results these weighted ones are worth. Both (N,)."""
    log_w = log_p - log_q
    w = np.exp(log_w - log_w.max())
    return float(w.sum() ** 2 / (w**2).sum())
