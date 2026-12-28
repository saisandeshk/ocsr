import numpy as np


def corrupt(
    y: np.ndarray, share: float, classes: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """The labels with a share of them replaced by random classes,
    and which ones were replaced. y: (N,), integers."""
    replaced = rng.random(len(y)) < share
    drawn = rng.integers(classes, size=len(y), dtype=y.dtype)
    return np.where(replaced, drawn, y), replaced


def expected_agreement(share: float, classes: int) -> float:
    """Which share of the new labels equals the old ones, on average."""
    return 1 - share + share / classes
