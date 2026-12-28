import numpy as np


def make_pairs(
    docs: list[list[str]], rng: np.random.Generator
) -> list[tuple[str, str, int]]:
    """A pair for each sentence with one after it: (a, next sentence, 1)
    or (a, one from another document, 0)."""
    if len(docs) < 2:
        raise ValueError("made-up pairs need a second document")
    pairs = []
    for i, doc in enumerate(docs):
        others = [
            sentence for j, other in enumerate(docs) if j != i for sentence in other
        ]
        for a, b in zip(doc, doc[1:]):
            if rng.random() < 0.5:
                pairs.append((a, b, 1))
            else:
                pairs.append((a, others[rng.integers(len(others))], 0))
    return pairs
