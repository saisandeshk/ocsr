import numpy as np


def shares(n: int, workers: int) -> list[slice]:
    """Neighboring parts of n rows, one per worker.

    The sizes differ by at most one, larger ones first.
    """
    size, left = divmod(n, workers)
    ends = [k * size + min(k, left) for k in range(workers + 1)]
    return [slice(start, end) for start, end in zip(ends, ends[1:])]


def local_step(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, int]:
    """The sum of the gradients of (x @ w - y) ** 2 over the rows of one worker,
    and their number. w: (D,)."""
    return 2 * X.T @ (X @ w - y), len(y)


def combine(messages: list[tuple[np.ndarray, int]]) -> np.ndarray:
    """The gradient of the mean loss over all rows, from the messages of all workers."""
    totals, rows = zip(*messages)
    return sum(totals) / sum(rows)
