def forward_seconds(compute: list[float], fetch: list[float], slots: int) -> float:
    """When the last layer is done, in seconds from the start.

    compute, fetch: the seconds of each layer on the GPU and on the network.
    slots: how many whole layers fit in memory.
    """
    fetched = 0.0
    done: list[float] = []  # when the computation of each layer ends
    for i, (c, f) in enumerate(zip(compute, fetch)):
        slot_free = done[i - slots] if i >= slots else 0.0
        fetched = max(fetched, slot_free) + f
        done.append(max(fetched, done[-1] if done else 0.0) + c)
    return done[-1]


def fewest_slots(compute: list[float], fetch: list[float]) -> int:
    """The smallest number of slots with which the pass is as fast
    as with one for every layer."""
    layers = len(compute)
    best = forward_seconds(compute, fetch, layers)
    return next(
        s
        for s in range(1, layers + 1)
        if forward_seconds(compute, fetch, s) <= best + 1e-9
    )
