import numpy as np


def gap(
    A: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray, prices: np.ndarray
) -> float:
    allowed = (A @ x <= b + 1e-7).all()
    proof = (prices >= -1e-7).all() and (abs(A.T @ prices - c) <= 1e-7).all()
    return float(b @ prices - c @ x) if allowed and proof else np.inf


def newton_step(
    A: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    x: np.ndarray,
    s: np.ndarray,
    prices: np.ndarray,
    target: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    missing = b - A @ x - s
    known = (target - s * prices - prices * missing) / s
    matrix = (A.T * (prices / s)) @ A
    dx = np.linalg.solve(matrix, c - A.T @ prices - A.T @ known)
    ds = missing - A @ dx
    return dx, ds, (target - s * prices - prices * ds) / s


def share(v: np.ndarray, dv: np.ndarray) -> float:
    """returns: how much of the step dv one can go so that v stays positive"""
    falling = dv < 0
    return min(1.0, 0.99 * np.min(-v[falling] / dv[falling], initial=np.inf))


def solve(
    A: np.ndarray, b: np.ndarray, c: np.ndarray
) -> tuple[np.ndarray, np.ndarray, int]:
    x, s, prices = np.zeros(A.shape[1]), np.maximum(b, 1.0), np.ones(len(b))
    for steps in range(101):
        if gap(A, b, c, x, prices) <= 1e-8 * (1 + abs(c @ x)):
            return x, prices, steps
        target = 0.1 * (s @ prices) / len(b)
        dx, ds, dprices = newton_step(A, b, c, x, s, prices, target)
        along, up = share(s, ds), share(prices, dprices)
        x, s, prices = x + along * dx, s + along * ds, prices + up * dprices
    raise ValueError("no plan is allowed, or there is no best one")
