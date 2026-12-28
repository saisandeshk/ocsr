from collections import Counter

import numpy as np


def trigram_next_distribution(
    sentences: list[list[str]], w1: str, w2: str, alpha: float = 1.0
) -> tuple[list[str], np.ndarray]:
    """The probability of each word after w1 w2, counted in the sentences,
    with alpha added to each count.

    Returns (vocab, probs): all words and "</s>", sorted, and one probability for each.
    """
    vocab = sorted({word for sentence in sentences for word in sentence} | {"</s>"})
    follows = Counter()
    for sentence in sentences:
        words = ["<s>", "<s>", *sentence, "</s>"]
        follows.update(
            c for a, b, c in zip(words, words[1:], words[2:]) if (a, b) == (w1, w2)
        )
    counts = np.array([follows[word] for word in vocab]) + alpha
    return vocab, counts / counts.sum()
