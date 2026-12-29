import numpy as np


def one_by_one(arrive: np.ndarray, flush: float) -> np.ndarray:
    """(N,): when each commit is safe if each has a flush of its own."""
    ...


def grouped(
    arrive: np.ndarray, flush: float, delay: float = 0.0
) -> tuple[np.ndarray, int]:
    """(N,): when each commit is safe if a flush saves all who are there when it
    begins. And how many flushes that takes."""
    ...
