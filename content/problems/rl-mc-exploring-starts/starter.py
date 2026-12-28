import numpy as np


def finish(Q: np.ndarray, s: int, a: int) -> list[tuple[int, int]]:
    """A game that begins by taking a of s matches,
    and goes on with the best moves of the table Q, (n + 1, 4).
    Returns each move as (matches before it, matches taken)."""
    ...


def learn(n: int, games: int, rng: np.random.Generator) -> np.ndarray:
    """The mean result of each move, (n + 1, 4),
    after so many games with a random start: 1 is a win, -1 a loss."""
    ...


# Ready to use:


def empty_table(n: int) -> np.ndarray:
    """(n + 1, 4), with 0 where taking a of s matches is allowed,
    and minus infinity elsewhere."""
    s, a = np.indices((n + 1, 4))
    return np.where((a >= 1) & (a <= s), 0.0, -np.inf)
