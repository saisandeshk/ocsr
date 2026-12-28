import numpy as np


def alarm_day(old: np.ndarray, new: np.ndarray, limit: float) -> int | None:
    """The first day on which |z| of all visitors so far exceeds the limit.

    old, new: (days, visitors), 0 or 1.
    """
    ...


def false_alarms(
    days: int,
    visitors: int,
    rate: float,
    limit: float,
    runs: int,
    rng: np.random.Generator,
) -> float:
    """The share of experiments that sound the alarm although both versions sell
    at the same rate."""
    ...
