import math
from collections.abc import Callable

import numpy as np


def left_open(open_places: int, steps: int) -> list[int]:
    """How many of the open places are still open after each step:
    few are filled at first, and many at the end."""
    return [
        math.floor(open_places * math.cos(math.pi / 2 * k / steps))
        for k in range(1, steps + 1)
    ]


def fill(
    predict: Callable[[np.ndarray], np.ndarray],
    tokens: np.ndarray,
    steps: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """The row tokens, (n,), with every -1 filled in.

    predict gives the probabilities, (n, V), for such a row.
    """
    tokens = tokens.copy()
    for left in left_open(int((tokens < 0).sum()), steps):
        p = predict(tokens)
        u = rng.random(len(tokens))
        drawn = (np.cumsum(p, axis=1) > u[:, None]).argmax(axis=1)
        confidence = p[np.arange(len(p)), drawn]
        places = np.flatnonzero(tokens < 0)
        surest = places[np.argsort(-confidence[places], kind="stable")][
            : len(places) - left
        ]
        tokens[surest] = drawn[surest]
    return tokens


# Ready to use:


def knows(pictures: np.ndarray, V: int) -> Callable[[np.ndarray], np.ndarray]:
    """A network that knows these pictures, (P, n),
    and says what stands where in those that fit best so far."""

    def predict(tokens: np.ndarray) -> np.ndarray:
        fits = ((pictures == tokens) & (tokens >= 0)).sum(axis=1)
        return (pictures[fits == fits.max()][:, :, None] == np.arange(V)).mean(axis=0)

    return predict
