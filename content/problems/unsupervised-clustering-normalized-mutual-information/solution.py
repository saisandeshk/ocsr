import numpy as np


def _entropy(labels: np.ndarray) -> float:
    p = np.unique(labels, return_counts=True)[1] / len(labels)
    return float(-(p * np.log(p)).sum())


def nmi(a: np.ndarray, b: np.ndarray) -> float:
    """What two labelings, (N,) each, tell about each other,
    divided by the mean of their entropies."""
    i, j = (np.unique(labels, return_inverse=True)[1] for labels in (a, b))
    alone = _entropy(i) + _entropy(j)
    if alone == 0:
        return 1.0
    shared = alone - _entropy(i * (j.max() + 1) + j)
    return float(np.clip(2 * shared / alone, 0, 1))


def chance_level(
    a: np.ndarray, b: np.ndarray, tries: int, rng: np.random.Generator
) -> float:
    """The mean NMI of a with shuffled copies of b."""
    return float(np.mean([nmi(a, rng.permutation(b)) for _ in range(tries)]))


def above_chance(
    a: np.ndarray, b: np.ndarray, tries: int, rng: np.random.Generator
) -> float:
    """The NMI, moved so that chance has 0 and equal labelings have 1."""
    chance = chance_level(a, b, tries, rng)
    return 0.0 if chance >= 1 - 1e-12 else (nmi(a, b) - chance) / (1 - chance)
