import numpy as np

Game = list[tuple[int, float]]


def surprises(game: Game, V: np.ndarray, gamma: float) -> np.ndarray:
    """For each step, what came and is expected now,
    minus what was expected before, (T,). A step: (state, reward)."""
    ...


def learn_by_steps(
    games: list[Game], start: np.ndarray, lr: float, gamma: float
) -> np.ndarray:
    """The table of guesses, (S,), corrected after every step by its surprise."""
    ...


def learn_by_ends(
    games: list[Game], start: np.ndarray, lr: float, gamma: float
) -> np.ndarray:
    """The table of guesses, (S,), corrected after each game by what really came."""
    ...
