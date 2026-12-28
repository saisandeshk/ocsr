import numpy as np


def char_ngrams(word: str, n_min: int, n_max: int) -> list[str]:
    """All pieces of <word> with n_min to n_max characters, short ones first,
    and then <word> itself."""
    text = f"<{word}>"
    pieces = [
        text[i : i + n]
        for n in range(n_min, n_max + 1)
        for i in range(len(text) - n + 1)
    ]
    return pieces if text in pieces else [*pieces, text]


def subword_embedding(
    word: str, table: dict[str, np.ndarray], n_min: int, n_max: int, dim: int
) -> np.ndarray:
    """The mean of the vectors of the word's pieces that are in the table.

    table: piece -> (dim,). Result: (dim,).
    """
    found = [
        table[piece] for piece in char_ngrams(word, n_min, n_max) if piece in table
    ]
    return np.mean(found, axis=0) if found else np.zeros(dim)
