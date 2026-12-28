def update_incremental_mean(estimate: float, count: int, reward: float) -> float:
    """The mean of count + 1 values: the first count have the mean estimate,
    and the last one is reward."""
    if count == 0:
        return float(reward)
    return estimate + (reward - estimate) / (count + 1)


def merge_means(a: tuple[float, int], b: tuple[float, int]) -> tuple[float, int]:
    """The mean and the count of all values, from the (mean, count) of two parts."""
    parts = [(mean, count) for mean, count in (a, b) if count]
    total = sum(count for _, count in parts)
    if not total:
        return 0.0, 0
    return sum(mean * count for mean, count in parts) / total, total
