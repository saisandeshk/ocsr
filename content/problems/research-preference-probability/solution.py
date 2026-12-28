import numpy as np


def preference_probability(r_a: float, r_b: float) -> float:
    """The probability that a beats b."""
    return float(np.exp(-np.logaddexp(0, r_b - r_a)))


def fit_ratings(wins: np.ndarray, rounds: int = 2000) -> np.ndarray:
    """The ratings that explain the results best, with mean 0.

    wins[i, j]: how often i has beaten j, (K, K).
    """
    games, won = wins + wins.T, wins.sum(axis=1)
    s = np.ones(len(wins))
    for _ in range(rounds):
        s = won / (games / (s[:, None] + s)).sum(axis=1)
        s /= s.mean()
    r = np.log(s)
    return r - r.mean()
