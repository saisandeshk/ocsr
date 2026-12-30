import numpy as np
from scipy.spatial.distance import cdist


def log_evidence(X: np.ndarray, y: np.ndarray, logs: np.ndarray) -> float:
    K = kernel(X, X, logs) + np.exp(logs[-1]) * np.eye(len(X))
    half = np.linalg.cholesky(K)
    solved = np.linalg.solve(half, y)
    log_det = 2 * np.log(np.diag(half)).sum()
    return float(-0.5 * (solved @ solved + log_det + len(X) * np.log(2 * np.pi)))


def slopes(X: np.ndarray, y: np.ndarray, logs: np.ndarray) -> np.ndarray:
    noise = np.exp(logs[-1])
    alike = kernel(X, X, logs)
    inverse = np.linalg.inv(alike + noise * np.eye(len(X)))
    solved = inverse @ y
    pull = np.outer(solved, solved) - inverse
    pull_alike = pull * alike
    result = np.empty_like(logs)
    for d, column in enumerate(X.T / np.exp(logs[:-2, None])):
        result[d] = (pull_alike * np.subtract.outer(column, column) ** 2).sum()
    result[-2] = pull_alike.sum()
    result[-1] = noise * np.trace(pull)
    return result / 2


def learn(X: np.ndarray, y: np.ndarray, start: np.ndarray) -> np.ndarray:
    logs, step, before = start.copy(), np.full(len(start), 0.1), np.zeros(len(start))
    for _ in range(1000):
        slope = slopes(X, y, logs)
        if abs(slope).max() < 0.01:
            return logs
        turned = slope * before < 0
        step = np.clip(step * np.where(turned, 0.5, 1.2), 0, 1)
        before = np.where(turned | (abs(slope) < 0.01), 0, slope)
        logs += step * np.sign(before)
    raise ValueError("no top was found")


# Ready to use:


def kernel(A: np.ndarray, B: np.ndarray, logs: np.ndarray) -> np.ndarray:
    """
    A: shape (N, D). B: shape (M, D). logs: shape (D + 2,)
    returns: shape (N, M), how similar the curve is at the places in A and in B
    """
    lengths = np.exp(logs[:-2])
    squared = cdist(A / lengths, B / lengths, "sqeuclidean")
    return np.exp(logs[-2] - squared / 2)


def predict(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, logs: np.ndarray
) -> np.ndarray:
    """returns: shape (M,), the mean of the curve at the new places"""
    K = kernel(X, X, logs) + np.exp(logs[-1]) * np.eye(len(X))
    return kernel(X_new, X, logs) @ np.linalg.solve(K, y)
