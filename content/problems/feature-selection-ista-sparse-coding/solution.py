import numpy as np

from _load import load_solution

soft_threshold = load_solution("problem-53-lasso-soft-threshold").soft_threshold


def objective(D: np.ndarray, y: np.ndarray, x: np.ndarray, lam: float) -> float:
    """Half the squared error of D x, plus lam times the sum of the absolute values.

    D: (n, d), y: (n,), x: (d,).
    """
    rest = y - D @ x
    return float(0.5 * rest @ rest + lam * np.abs(x).sum())


def ista(D: np.ndarray, y: np.ndarray, lam: float, steps: int) -> np.ndarray:
    """x, (d,), after so many rounds of gradient step and soft threshold, from 0."""
    L = np.linalg.norm(D, 2) ** 2
    x = np.zeros(D.shape[1])
    for _ in range(steps):
        x = soft_threshold(x - D.T @ (D @ x - y) / L, lam / L)
    return x


def fista(D: np.ndarray, y: np.ndarray, lam: float, steps: int) -> np.ndarray:
    """The same, with each step taken from a point a little beyond the last one."""
    L = np.linalg.norm(D, 2) ** 2
    x = z = np.zeros(D.shape[1])
    s = 1.0
    for _ in range(steps):
        x_new = soft_threshold(z - D.T @ (D @ z - y) / L, lam / L)
        s_new = (1 + np.sqrt(1 + 4 * s**2)) / 2
        z = x_new + (s - 1) / s_new * (x_new - x)
        x, s = x_new, s_new
    return x
