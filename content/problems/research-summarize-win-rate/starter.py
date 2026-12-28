import numpy as np


def win_rate(wins: np.ndarray) -> float:
    """The share of wins, (N,), in which a tie, 0.5, counts as half of one."""
    ...


def at_equal_length(
    wins: np.ndarray, new_length: np.ndarray, old_length: np.ndarray
) -> tuple[float, float]:
    """The win rate if both answers were equally long,
    and how much the length counts."""
    ...
