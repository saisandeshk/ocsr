from collections.abc import Callable

import numpy as np


def lookahead(
    w: np.ndarray,
    step: Callable[[np.ndarray], np.ndarray],
    k: int,
    alpha: float,
    rounds: int,
) -> np.ndarray:
    """The slow weights after each round, (rounds, D).

    w: (D,), where both sets of weights start.
    step: one step of an optimizer, (D,) -> (D,).
    """
    ...
