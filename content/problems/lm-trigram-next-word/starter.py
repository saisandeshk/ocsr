import numpy as np


def trigram_next_distribution(
    sentences: list[list[str]], w1: str, w2: str, alpha: float = 1.0
) -> tuple[list[str], np.ndarray]:
    """The probability of each word after w1 w2, counted in the sentences,
    with alpha added to each count.

    Returns (vocab, probs): all words and "</s>", sorted, and one probability for each.
    """
    ...
