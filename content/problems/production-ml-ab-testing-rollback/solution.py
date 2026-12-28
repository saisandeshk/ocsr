import numpy as np


def alarm_day(old: np.ndarray, new: np.ndarray, limit: float) -> int | None:
    """The first day on which |z| of all visitors so far exceeds the limit.

    old, new: (days, visitors), 0 or 1.
    """
    n = np.arange(1, len(old) + 1) * old.shape[1]
    p_old, p_new = np.cumsum(old.sum(axis=1)) / n, np.cumsum(new.sum(axis=1)) / n
    middle = (p_old + p_new) / 2
    error = np.sqrt(2 * middle * (1 - middle) / n)
    alarms = np.flatnonzero(np.abs(p_new - p_old) > limit * error)
    return int(alarms[0]) if len(alarms) else None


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
    alarms = 0
    for _ in range(runs):
        old = (rng.random((days, visitors)) < rate).astype(int)
        new = (rng.random((days, visitors)) < rate).astype(int)
        alarms += alarm_day(old, new, limit) is not None
    return alarms / runs
