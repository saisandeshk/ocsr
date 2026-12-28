def forward_seconds(compute: list[float], fetch: list[float], slots: int) -> float:
    """When the last layer is done, in seconds from the start.

    compute, fetch: the seconds of each layer on the GPU and on the network.
    slots: how many whole layers fit in memory.
    """
    ...


def fewest_slots(compute: list[float], fetch: list[float]) -> int:
    """The smallest number of slots with which the pass is as fast
    as with one for every layer."""
    ...
