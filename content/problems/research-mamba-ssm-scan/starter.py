import numpy as np


def ssm_scan(a: np.ndarray, b: np.ndarray, x: np.ndarray) -> list[float]:
    """All states of h = a h + b x, from h = 0.

    a, b: a number or one for each word. x: (T,).
    """
    ...


def combine(first: tuple, second: tuple) -> tuple:
    """The step that does the first and then the second.

    A step (a, u) stands for h -> a h + u.
    """
    ...


def scan_by_doubling(a: np.ndarray, u: np.ndarray) -> np.ndarray:
    """All states of h = a h + u, from h = 0, with one combination of all positions
    in each round. All (T, ...)."""
    ...
