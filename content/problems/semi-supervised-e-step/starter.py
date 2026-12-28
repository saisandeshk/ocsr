import numpy as np

from _load import load_solution

responsibilities = load_solution("problem-98-gmm-responsibility").responsibilities
groups_from = load_solution("problem-98-gmm-responsibility").groups_from

Model = tuple[np.ndarray, np.ndarray, np.ndarray]


def known_responsibilities(
    X: np.ndarray, y: np.ndarray, model: Model, weight: float = 1.0
) -> np.ndarray:
    """How much each row counts for each group, (N, K).

    X: (N, d). y: (N,), a class, or -1 if it is unknown.
    """
    ...


def semi_em(
    X: np.ndarray, y: np.ndarray, model: Model, rounds: int, weight: float = 1.0
) -> Model:
    """(shares, means, covs) after so many rounds with labeled and unlabeled rows."""
    ...


# Ready to use:


def start(X: np.ndarray, y: np.ndarray) -> Model:
    """A first model from the labeled rows: equal shares, their means,
    and round groups of width 1."""
    K, d = y.max() + 1, X.shape[1]
    means = np.array([X[y == k].mean(axis=0) for k in range(K)])
    return np.full(K, 1 / K), means, np.tile(np.eye(d), (K, 1, 1))
