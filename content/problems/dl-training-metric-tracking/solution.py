import math

import numpy as np


class MetricTracker:
    """The values of several metrics over the course of a training."""

    def __init__(self):
        self.history: dict[str, list[float]] = {}

    def record(self, name: str, value: float | np.ndarray) -> None:
        """Appends a number, or the number in an array with a single element."""
        self.history.setdefault(name, []).append(float(np.asarray(value).item()))

    def get_history(self, name: str) -> list[float]:
        """All values of this metric, in the order in which they came."""
        return list(self.history.get(name, []))

    def moving_average(self, name: str, window: int) -> list[float]:
        """For each value, the mean of the last window values up to it,
        or of as many as there are."""
        values = self.get_history(name)
        return [
            float(np.mean(values[max(0, end - window) : end]))
            for end in range(1, len(values) + 1)
        ]

    def best(self, name: str, mode: str = "min") -> float | None:
        """The smallest value, or the largest with mode="max". None if there is none."""
        if mode not in ("min", "max"):
            raise ValueError(f'mode is "min" or "max", not {mode!r}')
        values = [v for v in self.get_history(name) if not math.isnan(v)]
        return (min if mode == "min" else max)(values, default=None)
