import numpy as np


def follow(losses: np.ndarray, step: float) -> np.ndarray:
    """The shares of the advisers on each day, from the costs of the days before it.

    losses: (T, n), between 0 and 1. Returns (T, n).
    """
    ...


def solve_game(M: np.ndarray, rounds: int) -> tuple[np.ndarray, np.ndarray]:
    """Good mixes for both sides of a game: the rows (n,), the columns (m,).

    M: (n, m), what the row player pays to the column player, between 0 and 1.
    """
    ...


# Ready to use:


def bounds(M: np.ndarray, p: np.ndarray, q: np.ndarray) -> tuple[float, float]:
    """What the column player gets at least with q, and the row player pays at most
    with p. The value of the game lies between them."""
    return float((M @ q).min()), float((p @ M).max())
