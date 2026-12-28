from collections.abc import Callable

import numpy as np

from _load import load_solution

gradient = load_solution("math-partial-derivatives").gradient

Hill = Callable[[np.ndarray], float]


def slope_along(f: Hill, x: np.ndarray, direction: np.ndarray) -> float:
    """How much f rises at x per unit of way in this direction. x, direction: (N,)."""
    ...


def headings(
    f: Hill, x: np.ndarray, rise: float
) -> tuple[np.ndarray, np.ndarray] | None:
    """The directions of length 1, (2,), left and right of the steepest way up,
    in which f has the slope rise."""
    ...
