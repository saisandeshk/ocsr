import numpy as np


def wsd(
    steps: int,
    peak: float,
    warmup: int,
    low: float,
    landing: int | None = None,
    decay: int = 0,
) -> np.ndarray:
    """The learning rate of each step, (steps,): up in a line, flat,
    and from step landing on down to low."""
    ...
