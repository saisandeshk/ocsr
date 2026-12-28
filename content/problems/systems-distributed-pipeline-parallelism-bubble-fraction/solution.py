def step_seconds(stages: int, micro: int, t: float, h: float) -> float:
    """How long the whole batch takes through the pipeline, in seconds.

    t: what a stage needs for the arithmetic of the whole batch.
    h: what it needs more for each micro-batch.
    """
    return (micro + stages - 1) * (t / micro + h)


def best_micro(stages: int, batch: int, t: float, h: float) -> int:
    """The number of micro-batches, a divisor of batch,
    with which the step is shortest."""
    divisors = [m for m in range(1, batch + 1) if batch % m == 0]
    return min(divisors, key=lambda m: step_seconds(stages, m, t, h))
