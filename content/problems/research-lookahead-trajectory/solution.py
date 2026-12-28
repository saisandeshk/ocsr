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
    track = np.zeros((rounds, len(w)))
    slow = w
    for i in range(rounds):
        fast = slow.copy()
        for _ in range(k):
            fast = step(fast)
        slow = slow + alpha * (fast - slow)
        track[i] = slow
    return track
