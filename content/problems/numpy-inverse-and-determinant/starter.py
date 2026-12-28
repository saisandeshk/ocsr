import math

import numpy as np


def condition_number(A: np.ndarray) -> float:
    """The size of A times the size of its inverse.

    A: (N, N). math.inf if there is no inverse.
    """
    ...


def digits_left(A: np.ndarray, digits: float) -> float:
    """How many digits of the solution of A x = b can be trusted if b has this many.

    At least 0.
    """
    ...
