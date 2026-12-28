from collections.abc import Callable

import numpy as np

Score = Callable[[np.ndarray], np.ndarray]


def shift_score(
    old: np.ndarray,
    new: np.ndarray,
    fit: Callable[[np.ndarray, np.ndarray], Score],
    rng: np.random.Generator,
) -> float:
    """The AUC, on rows held back, of a classifier that tells new rows from old ones.

    old: (N, D). new: (M, D).
    """
    X = np.vstack([old, new])
    y = np.concatenate([np.zeros(len(old)), np.ones(len(new))])
    order = rng.permutation(len(X))
    train, test = order[: len(X) // 2], order[len(X) // 2 :]
    s = fit(X[train], y[train])(X[test])
    lead = s[y[test] == 1][:, None] - s[y[test] == 0][None, :]
    return float(np.mean(lead > 0) + 0.5 * np.mean(lead == 0))


# Ready to use:


def fit_curved(X: np.ndarray, y: np.ndarray) -> Score:
    """Logistic regression on the columns and all products of two of them,
    by Newton's method."""

    def features(X: np.ndarray) -> np.ndarray:
        i, j = np.triu_indices(X.shape[1])
        return np.hstack([np.ones((len(X), 1)), X, X[:, i] * X[:, j]])

    F = features(X)
    w = np.zeros(F.shape[1])
    for _ in range(8):
        p = 1 / (1 + np.exp(-np.clip(F @ w, -30, 30)))
        curve = (F * (p * (1 - p))[:, None]).T @ F + np.eye(len(w))
        w += np.linalg.solve(curve, F.T @ (y - p) - w)
    return lambda X: features(X) @ w
