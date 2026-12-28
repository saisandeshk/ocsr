import numpy as np


def bigram_counts(words: list[str]) -> tuple[np.ndarray, list[str]]:
    """How often each symbol follows each other one,
    with "." before and after every word.

    Returns (counts, itos). itos: "." and then all letters, sorted.
    counts: (V, V), first symbol by second.
    """
    ...
