import numpy as np

from _load import load_solution

auc_rank = load_solution("eval-auc-rank-statistic").auc_rank


def suspicious(X: np.ndarray, y: np.ndarray, limit: float = 0.98) -> list[int]:
    """The columns that sort the cases almost perfectly by themselves,
    the strongest first. X: (N, D). y: (N,), 0 or 1."""
    ...
