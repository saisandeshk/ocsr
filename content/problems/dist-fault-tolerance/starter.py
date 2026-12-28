def total_seconds(
    work: float, interval: float, save: float, restart: float, uptimes: list[float]
) -> float:
    """How long a training run takes with all its failures, in seconds.

    work: the seconds of computing.
    interval: how long it computes between two saves, which take save seconds.
    uptimes: how long each start runs until it fails.
    restart: the seconds after a failure until the next start.
    """
    ...


def best_interval(save: float, mtbf: float) -> float:
    """How long to compute between two saves, if a failure comes every mtbf
    seconds on average."""
    ...
