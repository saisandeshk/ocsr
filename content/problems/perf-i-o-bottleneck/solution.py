import heapq


def epoch(
    loads: list[float], step: float, workers: int, ahead: int
) -> tuple[float, float]:
    """The time until the GPU is done with all batches,
    and how long it had to wait in that time.

    loads: the seconds that each batch takes to load.
    step: the seconds that the GPU works on a batch.
    """
    free = [0.0] * workers  # when each worker has nothing to do
    taken: list[float] = []  # when the GPU took each batch
    done = 0.0
    for i, load in enumerate(loads):
        begin = heapq.heappop(free)
        if i >= ahead:
            begin = max(begin, taken[i - ahead])
        ready = begin + load
        heapq.heappush(free, ready)
        taken.append(max(done, ready))
        done = taken[-1] + step
    return done, done - step * len(loads)
