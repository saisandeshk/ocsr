import numpy as np


def heat_map(
    rows: np.ndarray, columns: np.ndarray, shape: tuple[int, int]
) -> np.ndarray:
    """How often each cell was clicked, as integers of this shape.

    rows, columns: (N,), one entry per click.
    """
    ...


def best_scores(players: np.ndarray, points: np.ndarray, count: int) -> np.ndarray:
    """The highest points of each player, (count,), and -inf without a game.

    players, points: (N,).
    """
    ...
