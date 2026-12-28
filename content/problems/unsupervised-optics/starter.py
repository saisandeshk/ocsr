import numpy as np


def optics(X: np.ndarray, min_points: int) -> tuple[np.ndarray, np.ndarray]:
    """(order, reach): the walk through all points, (N,),
    and what it cost to reach each point, (N,). X: (N, D)."""
    ...


def valleys(order: np.ndarray, reach: np.ndarray, eps: float) -> np.ndarray:
    """A group number for each point, (N,): each point that costs more than eps
    begins a new group."""
    ...
