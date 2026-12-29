import numpy as np


def gap(
    A: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray, prices: np.ndarray
) -> float:
    """
    x: shape (n,), a plan. prices: shape (m,), one for each constraint
    returns: how much better the best plan can be at most, or infinity
    """
    ...


def newton_step(
    A: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    x: np.ndarray,
    s: np.ndarray,
    prices: np.ndarray,
    target: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    s, prices: shape (m,), all positive
    returns: the changes of x, s and prices
    """
    ...


def solve(
    A: np.ndarray, b: np.ndarray, c: np.ndarray
) -> tuple[np.ndarray, np.ndarray, int]:
    """
    A: shape (m, n). b: shape (m,). c: shape (n,)
    returns: a best plan, the prices that prove it, and the number of steps
    """
    ...
