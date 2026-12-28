def first_at_least(times: list, x) -> int:
    """The position of the first entry of the sorted list that is x or larger,
    or len(times)."""
    # Everything before low is smaller than x, and everything from high on is not.
    low, high = 0, len(times)
    while low < high:
        mid = (low + high) // 2
        if times[mid] < x:
            low = mid + 1
        else:
            high = mid
    return low


def between(times: list, low, high) -> tuple[int, int]:
    """The pair (start, stop), so that times[start:stop] holds the entries
    with low <= t < high."""
    return first_at_least(times, low), first_at_least(times, high)
