import numpy as np


def strengths(wins: np.ndarray, steps: int = 1000) -> np.ndarray:
    """The strength of each player, (n,), with a geometric mean of 1.

    wins[i, j]: how often i has beaten j.
    """
    ...


def ratings(strengths: np.ndarray) -> np.ndarray:
    """The strengths as numbers like those in chess, (n,):
    400 points for a factor of 10."""
    ...


def chance(ratings: np.ndarray, i: int, j: int) -> float:
    """The probability that player i beats player j."""
    ...
