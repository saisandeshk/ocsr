import numpy as np


def make_pairs(
    docs: list[list[str]], rng: np.random.Generator
) -> list[tuple[str, str, int]]:
    """A pair for each sentence with one after it: (a, next sentence, 1)
    or (a, one from another document, 0)."""
    ...
