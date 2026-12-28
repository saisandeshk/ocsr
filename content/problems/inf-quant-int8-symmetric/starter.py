import numpy as np


def quantize(
    x: np.ndarray, limit: float, levels: int = 127
) -> tuple[np.ndarray, float]:
    """The nearest step for each value, int8 in the shape of x,
    and the height of a step."""
    ...


def restore(q: np.ndarray, scale: float) -> np.ndarray:
    """The floats that the whole numbers q stand for."""
    ...


def best_limit(x: np.ndarray, limits: list[float], levels: int = 127) -> float:
    """The limit with the smallest mean squared error."""
    ...
