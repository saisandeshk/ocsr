import numpy as np


def bill(demand: np.ndarray, r: int, reserved: float, on_demand: float) -> float:
    """The cost of all hours with r reserved servers, and the missing ones on demand.

    demand: (N,), servers per hour.
    """
    return float(
        len(demand) * r * reserved + np.maximum(demand - r, 0).sum() * on_demand
    )


def best_reservation(demand: np.ndarray, reserved: float, on_demand: float) -> int:
    """The number of reserved servers with the smallest bill,
    and the smallest of several."""
    # One more pays as long as (hours with more demand) * on_demand > (all hours) *
    # reserved. This can only change at a number that occurs in demand.
    levels = np.unique(np.append(demand, 0))
    above = len(demand) - np.searchsorted(np.sort(demand), levels, side="right")
    return int(levels[np.argmax(above * on_demand <= len(demand) * reserved)])
