def update_incremental_mean(estimate: float, count: int, reward: float) -> float:
    """The mean of count + 1 values: the first count have the mean estimate,
    and the last one is reward."""
    ...


def merge_means(a: tuple[float, int], b: tuple[float, int]) -> tuple[float, int]:
    """The mean and the count of all values, from the (mean, count) of two parts."""
    ...
