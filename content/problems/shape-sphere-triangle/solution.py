import numpy as np


def place(latitude: float, longitude: float) -> np.ndarray:
    """The point of the unit sphere with this latitude and longitude in degrees."""
    phi, lam = np.radians(latitude), np.radians(longitude)
    return np.array([np.cos(phi) * np.cos(lam), np.cos(phi) * np.sin(lam), np.sin(phi)])


def distance(a: np.ndarray, b: np.ndarray) -> float:
    """The length of the shortest way from a to b on the unit sphere."""
    return float(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b))


def _angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """The angle at a between the ways to b and to c."""
    to_b, to_c = np.cross(a, b), np.cross(a, c)
    return float(np.arctan2(np.linalg.norm(np.cross(to_b, to_c)), to_b @ to_c))


def angles(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> tuple[float, float, float]:
    """The angles of the triangle at a, b and c, in radians."""
    return _angle(a, b, c), _angle(b, c, a), _angle(c, a, b)


def area(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """The area of the triangle on the unit sphere."""
    return sum(angles(a, b, c)) - np.pi
