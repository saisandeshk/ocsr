import numpy as np


def pick_team(predictions: np.ndarray, y: np.ndarray, rounds: int) -> np.ndarray:
    """The share of each model, (M,), after so many rounds of adding the one that helps
    most. predictions: (M, N)."""
    ...
