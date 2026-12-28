import numpy as np


def ambiguity_decomposition(
    predictions: np.ndarray, target: np.ndarray, shares: np.ndarray | None = None
) -> tuple[float, float, float]:
    """(error of the team, mean error of the members, ambiguity).

    predictions: (M, N). target: (N,). shares: (M,).
    """
    if shares is None:
        shares = np.full(len(predictions), 1 / len(predictions))
    team = shares @ predictions
    team_error = np.mean((team - target) ** 2)
    mean_error = np.mean(shares @ (predictions - target) ** 2)
    ambiguity = np.mean(shares @ (predictions - team) ** 2)
    return float(team_error), float(mean_error), float(ambiguity)


def best_share(a: np.ndarray, b: np.ndarray, target: np.ndarray) -> float:
    """The share of b, from 0 to 1, with which (1 - s) * a + s * b has the smallest
    squared error. All (N,)."""
    apart = b - a
    size = apart @ apart
    if size == 0:
        return 0.0
    return float(np.clip(apart @ (target - a) / size, 0, 1))
