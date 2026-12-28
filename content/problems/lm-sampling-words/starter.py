import numpy as np


def sample_word(
    probs: np.ndarray, itos: list[str], rng: np.random.Generator, max_len: int = 50
) -> str:
    """A word drawn letter by letter from a table of pairs.
    itos[0] is its beginning and its end.

    probs: (V, V), the probability of each next symbol in the row of the present one.
    """
    ...
