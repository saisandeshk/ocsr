import numpy as np

from _load import load_solution

soft_threshold = load_solution("problem-53-lasso-soft-threshold").soft_threshold


def objective(D: np.ndarray, y: np.ndarray, x: np.ndarray, lam: float) -> float:
    """Half the squared error of D x, plus lam times the sum of the absolute values.

    D: (n, d), y: (n,), x: (d,).
    """
    ...


def ista(D: np.ndarray, y: np.ndarray, lam: float, steps: int) -> np.ndarray:
    """x, (d,), after so many rounds of gradient step and soft threshold, from 0."""
    ...


def fista(D: np.ndarray, y: np.ndarray, lam: float, steps: int) -> np.ndarray:
    """The same, with each step taken from a point a little beyond the last one."""
    ...
