import numpy as np


def solve_analogy(E: np.ndarray, vocab: list[str], a: str, b: str, c: str) -> str:
    """The word d for which "a is to b as c is to d".

    E: (V, d), one row for each word of vocab.
    """
    asked = [vocab.index(word) for word in (a, b, c)]
    e_a, e_b, e_c = E[asked]
    lengths = np.linalg.norm(E, axis=1)
    # The length of the target would divide all scores alike, so it is left out.
    scores = np.divide(
        E @ (e_b - e_a + e_c), lengths, out=np.zeros(len(E)), where=lengths > 0
    )
    scores[asked] = -np.inf
    return vocab[int(np.argmax(scores))]
