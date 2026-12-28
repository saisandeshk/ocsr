import math
from collections.abc import Callable

import numpy as np


def expected_improvement(mean: np.ndarray, std: np.ndarray, best: float) -> np.ndarray:
    """How far above the best score each of M candidates can be expected to lie.

    mean, std: (M,).
    """
    ...


def search(
    score: Callable[[float], float],
    candidates: np.ndarray,
    tried: list[int],
    rounds: int,
) -> list[int]:
    """The indices of all candidates that were run: those of tried,
    then the most promising one in each round."""
    ...


# Ready to use:


def normal_pdf(z: np.ndarray) -> np.ndarray:
    return np.exp(-(z**2) / 2) / math.sqrt(2 * math.pi)


def normal_cdf(z: np.ndarray) -> np.ndarray:
    return np.array([math.erfc(-v / math.sqrt(2)) / 2 for v in z])


def posterior(
    x: np.ndarray, y: np.ndarray, at: np.ndarray, width: float = 0.2
) -> tuple[np.ndarray, np.ndarray]:
    """Mean and standard deviation of the score at the places at,
    from the scores y at the places x."""

    def near(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return np.exp(-((a[:, None] - b[None, :]) ** 2) / (2 * width**2))

    scale = y.std() or 1.0
    known, across = near(x, x) + 1e-8 * np.eye(len(x)), near(at, x)
    mean = y.mean() + across @ np.linalg.solve(known, y - y.mean())
    variance = 1 - np.sum(across * np.linalg.solve(known, across.T).T, axis=1)
    return mean, scale * np.sqrt(np.clip(variance, 0, None))
