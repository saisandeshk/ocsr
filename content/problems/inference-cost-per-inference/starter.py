import numpy as np


def bill(demand: np.ndarray, r: int, reserved: float, on_demand: float) -> float:
    """The cost of all hours with r reserved servers, and the missing ones on demand.

    demand: (N,), servers per hour.
    """
    ...


def best_reservation(demand: np.ndarray, reserved: float, on_demand: float) -> int:
    """The number of reserved servers with the smallest bill,
    and the smallest of several."""
    ...
