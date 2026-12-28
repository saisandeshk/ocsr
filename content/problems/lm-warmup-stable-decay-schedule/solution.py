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
    if landing is not None and (landing < warmup or decay < 1):
        raise ValueError(
            "a landing takes at least one step and begins after the warmup"
        )
    rate = np.full(steps, float(peak))
    t = np.arange(steps)
    if landing is not None:
        down = np.clip((t - landing + 1) / decay, 0, 1)
        rate = peak + down * (low - peak)
    return np.where(t < warmup, peak * (t + 1) / max(warmup, 1), rate)
