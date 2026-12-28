import numpy as np


def strengths(wins: np.ndarray, steps: int = 1000) -> np.ndarray:
    """The strength of each player, (n,), with a geometric mean of 1.

    wins[i, j]: how often i has beaten j.
    """
    duels, won, p = wins + wins.T, wins.sum(axis=1), np.ones(len(wins))
    for _ in range(steps):
        p = won / (duels / (p[:, None] + p)).sum(axis=1)
        p /= np.exp(np.log(p).mean())
    return p


def ratings(strengths: np.ndarray) -> np.ndarray:
    """The strengths as numbers like those in chess, (n,):
    400 points for a factor of 10."""
    return 1000 + 400 * np.log10(strengths)


def chance(ratings: np.ndarray, i: int, j: int) -> float:
    """The probability that player i beats player j."""
    return float(1 / (1 + 10 ** ((ratings[j] - ratings[i]) / 400)))
