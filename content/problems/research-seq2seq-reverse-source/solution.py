import numpy as np


def encoder_batch(sentences: list[list[int]], pad: int = 0) -> np.ndarray:
    """The sentences turned around, with filler on the left, (N, S),
    where S is the length of the longest."""
    S = max(map(len, sentences), default=0)
    batch = np.full((len(sentences), S), pad)
    for row, words in zip(batch, sentences):
        row[S - len(words) :] = words[::-1]
    return batch


def distances(align: np.ndarray, S: int, turned: bool) -> np.ndarray:
    """The steps between reading source word align[j] and writing target word j,
    for each j. align: (T,). Returns (T,)."""
    align = np.asarray(align)
    read = S - 1 - align if turned else align
    return S + np.arange(len(align)) - read
