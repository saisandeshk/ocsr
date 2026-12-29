import numpy as np


def place(latitude: float, longitude: float) -> np.ndarray:
    """The point of the unit sphere with this latitude and longitude in degrees."""
    ...


def distance(a: np.ndarray, b: np.ndarray) -> float:
    """The length of the shortest way from a to b on the unit sphere."""
    ...


def angles(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> tuple[float, float, float]:
    """The angles of the triangle at a, b and c, in radians."""
    ...


def area(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """The area of the triangle on the unit sphere."""
    ...
