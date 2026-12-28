from collections.abc import Callable

import numpy as np

from _load import load_solution

gradient = load_solution("math-partial-derivatives").gradient

Hill = Callable[[np.ndarray], float]


def slope_along(f: Hill, x: np.ndarray, direction: np.ndarray) -> float:
    """How much f rises at x per unit of way in this direction. x, direction: (N,)."""
    return float(gradient(f, x) @ direction / np.linalg.norm(direction))


def headings(
    f: Hill, x: np.ndarray, rise: float
) -> tuple[np.ndarray, np.ndarray] | None:
    """The directions of length 1, (2,), left and right of the steepest way up,
    in which f has the slope rise."""
    g = gradient(f, x)
    steepest = np.linalg.norm(g)
    if abs(rise) > steepest:
        return None
    up, left = g / steepest, np.array([-g[1], g[0]]) / steepest
    cos = rise / steepest
    sin = np.sqrt(1 - cos**2)
    return cos * up + sin * left, cos * up - sin * left
