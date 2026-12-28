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
    ...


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
    ...
