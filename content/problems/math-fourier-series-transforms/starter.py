import numpy as np


def strength(signal: np.ndarray, turns: int) -> float:
    """The height of the wave with this many full turns within the signal, (N,)."""
    ...


def notes(signal: np.ndarray, rate: float, count: int) -> list[float]:
    """The frequencies of the strongest waves, in turns per second, from low to high.

    signal: (N,).
    """
    ...
