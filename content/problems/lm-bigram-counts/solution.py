import numpy as np


def bigram_counts(words: list[str]) -> tuple[np.ndarray, list[str]]:
    """How often each symbol follows each other one,
    with "." before and after every word.

    Returns (counts, itos). itos: "." and then all letters, sorted.
    counts: (V, V), first symbol by second.
    """
    itos = [".", *sorted(set("".join(words)))]
    stoi = {symbol: i for i, symbol in enumerate(itos)}
    counts = np.zeros((len(itos), len(itos)), dtype=np.int64)
    for word in words:
        symbols = [".", *word, "."]
        for first, second in zip(symbols, symbols[1:]):
            counts[stoi[first], stoi[second]] += 1
    return counts, itos
