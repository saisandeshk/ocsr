import numpy as np


def pick_team(predictions: np.ndarray, y: np.ndarray, rounds: int) -> np.ndarray:
    """The share of each model, (M,), after so many rounds of adding the one that helps
    most. predictions: (M, N)."""
    chosen = np.zeros(len(predictions))
    team = np.zeros(len(y))
    for size in range(1, rounds + 1):
        errors = (((team + predictions) / size - y) ** 2).mean(axis=1)
        best = errors.argmin()
        chosen[best] += 1
        team += predictions[best]
    return chosen / rounds
