import numpy as np


def strength(signal: np.ndarray, turns: int) -> float:
    """The height of the wave with this many full turns within the signal, (N,)."""
    N = len(signal)
    angle = 2 * np.pi * turns * np.arange(N) / N
    return float(np.hypot(signal @ np.cos(angle), signal @ np.sin(angle)) * 2 / N)


def notes(signal: np.ndarray, rate: float, count: int) -> list[float]:
    """The frequencies of the strongest waves, in turns per second, from low to high.

    signal: (N,).
    """
    N = len(signal)
    strengths = [strength(signal, k) for k in range(1, (N + 1) // 2)]
    strongest = np.argsort(strengths)[-count:] + 1
    return sorted(float(k * rate / N) for k in strongest)
