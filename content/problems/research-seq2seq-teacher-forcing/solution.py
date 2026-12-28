from collections.abc import Callable
from typing import Any

import numpy as np


def run_decoder(
    step: Callable[[int, Any], tuple[np.ndarray, Any]],
    state: Any,
    start: int,
    targets: np.ndarray,
    teacher: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The words that the model says, (T,).

    step: (word, state) -> (scores (V,), state). targets: (T,), the right words.
    """
    said = np.zeros(len(targets), dtype=int)
    word = start
    for t in range(len(targets)):
        if t > 0:
            word = targets[t - 1] if rng.random() < teacher else said[t - 1]
        scores, state = step(int(word), state)
        said[t] = np.argmax(scores)
    return said
