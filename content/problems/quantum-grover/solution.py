import math

import numpy as np


def chances(size: int, marked: list[int], rounds: int) -> np.ndarray:
    """The probability of measuring a marked box after 0, 1, … rounds: (rounds + 1,)."""
    state = np.full(size, 1 / math.sqrt(size))
    found = [np.sum(state[marked] ** 2)]
    for _ in range(rounds):
        state[marked] *= -1
        state = 2 * state.mean() - state
        found.append(np.sum(state[marked] ** 2))
    return np.array(found)


def best_rounds(size: int, count: int) -> int:
    """How many rounds bring the state closest to the marked boxes, if there are `count`
    of them."""
    angle = math.asin(math.sqrt(count / size))
    return round(math.pi / (4 * angle) - 1 / 2)
