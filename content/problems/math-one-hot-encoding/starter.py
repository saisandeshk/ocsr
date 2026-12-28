from collections.abc import Sequence

import numpy as np


def learn_words(column: Sequence[str], least: int = 1) -> list[str]:
    """All different words that come up at least this often, in alphabetical order."""
    ...


def encode(column: Sequence[str], words: list[str]) -> np.ndarray:
    """A table with a 1 in the column of each word,
    and a row of zeros for an unknown one. Returns (N, len(words))."""
    ...
