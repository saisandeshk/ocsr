import numpy as np


def average_nll(words: list[str], probs: np.ndarray, itos: list[str]) -> float:
    """The mean of -log p over all pairs of all words,
    each read with itos[0] in front and behind it."""
    stoi = {symbol: i for i, symbol in enumerate(itos)}
    found = []
    for word in words:
        ids = [0, *(stoi[symbol] for symbol in word), 0]
        found += [probs[first, second] for first, second in zip(ids, ids[1:])]
    with np.errstate(divide="ignore"):  # the logarithm of 0 is meant
        return float(-np.log(found).mean())
