import numpy as np


def importance_mean(
    values: np.ndarray, log_p: np.ndarray, log_q: np.ndarray
) -> tuple[float, float]:
    """The mean of the values under p, from points drawn from q, and its standard error.

    All (N,).
    """
    ...


def effective_number(log_p: np.ndarray, log_q: np.ndarray) -> float:
    """How many equally weighted results these weighted ones are worth. Both (N,)."""
    ...
