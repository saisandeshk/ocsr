import numpy as np


def one_by_one(arrive: np.ndarray, flush: float) -> np.ndarray:
    """(N,): when each commit is safe if each has a flush of its own."""
    done, free = np.empty(len(arrive)), 0.0
    for i, t in enumerate(arrive):
        free = done[i] = max(t, free) + flush
    return done


def grouped(
    arrive: np.ndarray, flush: float, delay: float = 0.0
) -> tuple[np.ndarray, int]:
    """(N,): when each commit is safe if a flush saves all who are there when it
    begins. And how many flushes that takes."""
    done, free = np.empty(len(arrive)), 0.0
    first = flushes = 0
    while first < len(arrive):
        begin = max(arrive[first], free) + delay
        behind = np.searchsorted(arrive, begin, side="right")
        free = done[first:behind] = begin + flush
        first, flushes = behind, flushes + 1
    return done, flushes
