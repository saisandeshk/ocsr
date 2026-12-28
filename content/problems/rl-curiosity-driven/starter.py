import math
from collections.abc import Callable, Sequence

import numpy as np


def errors(seen: np.ndarray, rate: float) -> np.ndarray:
    """How wrong the guess was at each visit of a place, (T,),
    if (T, D) was seen and the guess learns with this rate."""
    ...


def progress(errors: Sequence[float], k: int) -> float:
    """How much the mean of k errors has fallen from the last but one group
    of k to the last."""
    ...


def explore(
    places: dict[str, Callable[[int], np.ndarray]],
    visits: int,
    rate: float,
    k: int,
    by: str,
) -> dict[str, int]:
    """How often an agent goes to each place that seeks "surprise" or "progress"."""
    ...
