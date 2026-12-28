import numpy as np


def train(
    w: np.ndarray,
    bites: list[tuple[np.ndarray, int]],
    every: int,
    lr: float,
    limit: float,
) -> tuple[np.ndarray, int]:
    """The weights after all steps, (D,), and the number of steps,
    if each step uses every bites.

    A bite: the sum of the gradients of its tokens, (D,), and how many tokens these are.
    """
    ...
