import numpy as np

Summary = tuple[int, np.ndarray, float]


def summary(X: np.ndarray) -> Summary:
    """(number, sum, sum of the squared lengths) of some points, (N, D)."""
    ...


def join(a: Summary, b: Summary) -> Summary:
    """The summary of two heaps together."""
    ...


def radius(a: Summary) -> float:
    """The root of the mean squared distance of the points to their center."""
    ...


def birch(X: np.ndarray, threshold: float) -> list[Summary]:
    """Summaries of small heaps, each with a radius of at most the threshold,
    from one pass through X, (N, D)."""
    ...
