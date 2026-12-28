import math


def total_seconds(
    work: float, interval: float, save: float, restart: float, uptimes: list[float]
) -> float:
    """How long a training run takes with all its failures, in seconds.

    work: the seconds of computing.
    interval: how long it computes between two saves, which take save seconds.
    uptimes: how long each start runs until it fails.
    restart: the seconds after a failure until the next start.
    """
    total = 0
    for uptime in [*uptimes, math.inf]:
        needed = work + save * (math.ceil(work / interval) - 1)
        if needed <= uptime:
            return total + needed
        total += uptime + restart
        work -= uptime // (interval + save) * interval  # only whole rounds are saved
    return total


def best_interval(save: float, mtbf: float) -> float:
    """How long to compute between two saves, if a failure comes every mtbf
    seconds on average."""
    return math.sqrt(2 * save * mtbf)
