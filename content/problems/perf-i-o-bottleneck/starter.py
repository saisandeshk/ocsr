def epoch(
    loads: list[float], step: float, workers: int, ahead: int
) -> tuple[float, float]:
    """The time until the GPU is done with all batches,
    and how long it had to wait in that time.

    loads: the seconds that each batch takes to load.
    step: the seconds that the GPU works on a batch.
    """
    ...
