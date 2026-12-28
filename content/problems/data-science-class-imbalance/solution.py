import numpy as np


def thin_out(y: np.ndarray, keep: float, rng: np.random.Generator) -> np.ndarray:
    """The indices of all rows with y = 1 and of a random share keep of those
    with y = 0, in increasing order."""
    return np.flatnonzero((y == 1) | (rng.random(len(y)) < keep))


def make_rare(p: np.ndarray, keep: float) -> np.ndarray:
    """The real probabilities, from those of a model that has seen only the share keep
    of the negatives."""
    return keep * p / (keep * p + 1 - p)
