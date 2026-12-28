import numpy as np


def neighbor_counts(token_ids: np.ndarray, window: int, vocab: int) -> np.ndarray:
    """How often each word stands at most `window` places
    from each other word, (V, V)."""
    table = np.zeros((vocab, vocab))
    for distance in range(1, min(window, len(token_ids) - 1) + 1):
        left, right = token_ids[:-distance], token_ids[distance:]
        np.add.at(table, (left, right), 1)
        np.add.at(table, (right, left), 1)
    return table


def ppmi(counts: np.ndarray) -> np.ndarray:
    """The logarithm of how much more often than by chance two words
    meet, or 0, (V, V)."""
    i, j = np.nonzero(counts)
    rows, columns = counts.sum(axis=1), counts.sum(axis=0)
    result = np.zeros(counts.shape)
    result[i, j] = np.maximum(
        0, np.log(counts[i, j] * counts.sum() / (rows[i] * columns[j]))
    )
    return result
