def finish_time(
    compute: list[float],
    sizes: list[float],
    bucket: float,
    latency: float,
    bandwidth: float,
) -> float:
    """When the backward pass is over and the last bucket has arrived,
    in seconds from the start.

    compute: the seconds of each layer, in the order of the backward pass.
    sizes: the bytes of its gradient.
    bucket: how many bytes are collected before they are sent.
    bandwidth: bytes per second.
    """
    now = free = 0.0  # when the layers so far are done, and when the network is
    held = 0.0
    for i, (seconds, size) in enumerate(zip(compute, sizes)):
        now += seconds
        held += size
        if held >= bucket or (held > 0 and i == len(sizes) - 1):
            free = max(now, free) + latency + held / bandwidth
            held = 0.0
    return max(now, free)


def best_bucket(
    compute: list[float],
    sizes: list[float],
    buckets: list[float],
    latency: float,
    bandwidth: float,
) -> float:
    """The size of a bucket with which the step ends first.

    Of equally good ones, the smallest.
    """
    return min(
        sorted(buckets),
        key=lambda b: finish_time(compute, sizes, b, latency, bandwidth),
    )
