import numpy as np


def balance_loss(probs: np.ndarray, chosen: np.ndarray) -> float:
    """1 for an even load, up to E if one expert gets everything.

    probs: (N, E). chosen: an expert each, (N,).
    """
    ...


def adjust(bias: np.ndarray, load: np.ndarray, step: float) -> np.ndarray:
    """The bias (E,) one step lower for each expert above the mean load,
    and one step higher for each below."""
    ...


def even_out(
    scores: np.ndarray, step: float, rounds: int
) -> tuple[np.ndarray, np.ndarray]:
    """The bias (E,) after so many rounds, and the share of the words of each expert
    in each round, (rounds, E)."""
    ...
