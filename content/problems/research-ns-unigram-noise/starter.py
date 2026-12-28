import numpy as np


def noise(counts: np.ndarray, power: float = 0.75) -> np.ndarray:
    """The probability of each word to be drawn, (V,): its count to the power,
    divided by the sum."""
    ...


def build_table(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each of the V boxes, the share of its own word,
    and the word that gets the rest: keep and other."""
    ...


def draw(
    keep: np.ndarray, other: np.ndarray, rng: np.random.Generator, size: int
) -> np.ndarray:
    """So many random words, each from two random numbers."""
    ...
