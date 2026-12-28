import numpy as np

from _load import load_solution

auc_rank = load_solution("eval-auc-rank-statistic").auc_rank


def suspicious(X: np.ndarray, y: np.ndarray, limit: float = 0.98) -> list[int]:
    """The columns that sort the cases almost perfectly by themselves,
    the strongest first. X: (N, D). y: (N,), 0 or 1."""

    def strength(column):
        # A gap counts as lower than every number: "filled or not" can be the answer.
        area = auc_rank(np.where(np.isnan(column), -np.inf, column), y)
        return max(area, 1 - area)

    strengths = [strength(column) for column in X.T]
    found = [d for d, s in enumerate(strengths) if s >= limit]
    return sorted(found, key=lambda d: -strengths[d])
