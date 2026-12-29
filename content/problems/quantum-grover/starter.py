import math

import numpy as np


def chances(size: int, marked: list[int], rounds: int) -> np.ndarray:
    """The probability of measuring a marked box after 0, 1, … rounds: (rounds + 1,)."""
    ...


def best_rounds(size: int, count: int) -> int:
    """How many rounds bring the state closest to the marked boxes, if there are `count`
    of them."""
    ...
