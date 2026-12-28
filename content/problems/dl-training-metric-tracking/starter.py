import numpy as np


class MetricTracker:
    """The values of several metrics over the course of a training."""

    def __init__(self):
        ...

    def record(self, name: str, value: float | np.ndarray) -> None:
        """Appends a number, or the number in an array with a single element."""
        ...

    def get_history(self, name: str) -> list[float]:
        """All values of this metric, in the order in which they came."""
        ...

    def moving_average(self, name: str, window: int) -> list[float]:
        """For each value, the mean of the last window values up to it,
        or of as many as there are."""
        ...

    def best(self, name: str, mode: str = "min") -> float | None:
        """The smallest value, or the largest with mode="max". None if there is none."""
        ...
