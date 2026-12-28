import numpy as np


def nmi(a: np.ndarray, b: np.ndarray) -> float:
    """What two labelings, (N,) each, tell about each other,
    divided by the mean of their entropies."""
    ...


def chance_level(
    a: np.ndarray, b: np.ndarray, tries: int, rng: np.random.Generator
) -> float:
    """The mean NMI of a with shuffled copies of b."""
    ...


def above_chance(
    a: np.ndarray, b: np.ndarray, tries: int, rng: np.random.Generator
) -> float:
    """The NMI, moved so that chance has 0 and equal labelings have 1."""
    ...
