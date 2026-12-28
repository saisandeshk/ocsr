def variety(samples: list[list], n: int) -> tuple[float, float]:
    """How many of the n-grams are different ones: within each text on average,
    and across all texts together.

    samples: the texts, each a list of tokens. Returns two numbers from 0 to 1.
    """
    pieces = [
        [tuple(text[i : i + n]) for i in range(len(text) - n + 1)] for text in samples
    ]
    pieces = [p for p in pieces if p]
    if not pieces:
        return 0.0, 0.0
    within = sum(share(p) for p in pieces) / len(pieces)
    return within, share([piece for p in pieces for piece in p])


def share(pieces: list[tuple]) -> float:
    return len(set(pieces)) / len(pieces)
