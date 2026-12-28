import numpy as np


def step_probabilities(
    A: np.ndarray, before: int, now: int, p: float, q: float
) -> np.ndarray:
    """The probability of each node to be next, (N,),
    for a walker that went from `before` to `now`."""
    ...


def walk(
    A: np.ndarray, start: int, length: int, p: float, q: float, rng: np.random.Generator
) -> np.ndarray:
    """One walk of `length` nodes that begins at `start`, (length,)."""
    ...
