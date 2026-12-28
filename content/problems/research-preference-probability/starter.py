import numpy as np


def preference_probability(r_a: float, r_b: float) -> float:
    """The probability that a beats b."""
    ...


def fit_ratings(wins: np.ndarray, rounds: int = 2000) -> np.ndarray:
    """The ratings that explain the results best, with mean 0.

    wins[i, j]: how often i has beaten j, (K, K).
    """
    ...
