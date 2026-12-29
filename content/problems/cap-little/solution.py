from collections import Counter


def in_progress(log: list[tuple[float, float]]) -> tuple[float, int]:
    """The mean and the largest number of requests in progress."""
    times = _time_at_each_level(log)
    return sum(n * t for n, t in times.items()) / sum(times.values()), max(times)


def pool_size(log: list[tuple[float, float]], share: float) -> int:
    """The smallest number that is exceeded for at most this share of the time."""
    times = _time_at_each_level(log)
    allowed, size = share * sum(times.values()), max(times)
    above = 0.0
    while size > 0 and above + times[size] <= allowed:
        above += times[size]
        size -= 1
    return size


def _time_at_each_level(log):
    """For how long exactly so many requests were in progress."""
    changes = [(start, 1) for start, _ in log] + [(end, -1) for _, end in log]
    changes.sort()
    times, level = Counter(), 0
    for (now, step), (later, _) in zip(changes, changes[1:]):
        level += step
        if later > now:
            times[level] += later - now
    return times
