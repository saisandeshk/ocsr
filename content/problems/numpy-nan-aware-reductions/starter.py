import numpy as np

Summary = tuple[np.ndarray, np.ndarray, np.ndarray]


def summary(X: np.ndarray) -> Summary:
    """Number, mean and sum of squared distances from the mean for each column
    of X, (N, D), without the gaps."""
    ...


def merge(a: Summary, b: Summary) -> Summary:
    """The summary of two pieces together."""
    ...


def spread(s: Summary) -> np.ndarray:
    """The standard deviation of each column, (D,),
    and nan where there are no values."""
    ...
