import numpy as np


def char_ngrams(word: str, n_min: int, n_max: int) -> list[str]:
    """All pieces of <word> with n_min to n_max characters, short ones first,
    and then <word> itself."""
    ...


def subword_embedding(
    word: str, table: dict[str, np.ndarray], n_min: int, n_max: int, dim: int
) -> np.ndarray:
    """The mean of the vectors of the word's pieces that are in the table.

    table: piece -> (dim,). Result: (dim,).
    """
    ...
