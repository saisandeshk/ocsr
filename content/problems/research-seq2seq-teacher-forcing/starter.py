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
    ...
