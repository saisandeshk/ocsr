import numpy as np


def noise(counts: np.ndarray, power: float = 0.75) -> np.ndarray:
    """The probability of each word to be drawn, (V,): its count to the power,
    divided by the sum."""
    weights = np.asarray(counts, dtype=float) ** power
    return weights / weights.sum()


def build_table(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each of the V boxes, the share of its own word,
    and the word that gets the rest: keep and other."""
    owns = (p * len(p)).tolist()
    keep, other = np.ones(len(p)), np.arange(len(p))
    poor = [i for i, boxes in enumerate(owns) if boxes < 1]
    rich = [i for i, boxes in enumerate(owns) if boxes >= 1]
    while poor and rich:
        small, large = poor.pop(), rich.pop()
        keep[small], other[small] = owns[small], large
        owns[large] -= 1 - owns[small]
        (poor if owns[large] < 1 else rich).append(large)
    return keep, other


def draw(
    keep: np.ndarray, other: np.ndarray, rng: np.random.Generator, size: int
) -> np.ndarray:
    """So many random words, each from two random numbers."""
    box = rng.integers(len(keep), size=size)
    height = rng.random(size)
    return np.where(height < keep[box], box, other[box])
