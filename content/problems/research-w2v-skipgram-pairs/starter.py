import numpy as np


def neighbor_counts(token_ids: np.ndarray, window: int, vocab: int) -> np.ndarray:
    """How often each word stands at most `window` places
    from each other word, (V, V)."""
    ...


def ppmi(counts: np.ndarray) -> np.ndarray:
    """The logarithm of how much more often than by chance two words
    meet, or 0, (V, V)."""
    ...
