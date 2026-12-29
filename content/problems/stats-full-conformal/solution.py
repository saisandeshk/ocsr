import math

import numpy as np


def rank(n: int, alpha: float) -> int:
    return math.ceil((n + 1) * (1 - alpha) - 1e-9)


def radius(errors: np.ndarray, alpha: float) -> float:
    k = rank(len(errors), alpha)
    return float(np.sort(errors)[k - 1]) if k <= len(errors) else math.inf


def error_lines(
    X: np.ndarray, y: np.ndarray, x_new: np.ndarray, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    rows = np.vstack([X, x_new])
    inner = rows.T @ rows + lam * np.eye(X.shape[1])
    rest = np.eye(len(rows)) - rows @ np.linalg.solve(inner, rows.T)
    return rest[:, :-1] @ y, rest[:, -1]


def prediction_set(
    X: np.ndarray, y: np.ndarray, x_new: np.ndarray, lam: float, alpha: float
) -> list[tuple[float, float]]:
    a, b = error_lines(X, y, x_new, lam)
    k = rank(len(y), alpha)
    with np.errstate(divide="ignore", invalid="ignore"):
        equal = (a[-1] - a[:-1]) / (b[:-1] - b[-1])
        opposite = -(a[-1] + a[:-1]) / (b[:-1] + b[-1])
    places = np.concatenate([equal, opposite])
    places = np.unique(places[np.isfinite(places)].round(9)).tolist()
    edges = [-math.inf, *places, math.inf]
    if places:
        middles = [(low + high) / 2 for low, high in zip(places, places[1:])]
        tests = [places[0] - 1, *middles, places[-1] + 1]
    else:
        tests = [0.0]
    found: list[tuple[float, float]] = []
    for low, high, z in zip(edges, edges[1:], tests):
        errors = abs(a + b * z)
        if (errors[:-1] < errors[-1]).sum() < k:
            if found and found[-1][1] == low:
                low = found.pop()[0]
            found.append((low, high))
    return found
