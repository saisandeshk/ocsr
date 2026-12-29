import numpy as np


def _measure(points, triangles):
    """For each corner the sum of its angles and the area of its triangles."""
    points, triangles = np.asarray(points, float), np.asarray(triangles)
    turns, areas = np.zeros(len(points)), np.zeros(len(points))
    for k in range(3):
        a, b, c = points[np.roll(triangles, -k, axis=1)].transpose(1, 0, 2)
        cross = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        dot = np.sum((b - a) * (c - a), axis=1)
        np.add.at(turns, triangles[:, k], np.arctan2(cross, dot))
        np.add.at(areas, triangles[:, k], cross / 2)
    return turns, areas


def defects(points: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """What is missing for a full turn at each corner, in radians."""
    return 2 * np.pi - _measure(points, triangles)[0]


def density(points: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """The defect of each corner, divided by a third of the area of its triangles."""
    turns, areas = _measure(points, triangles)
    return (2 * np.pi - turns) / (areas / 3)


def total(points: np.ndarray, triangles: np.ndarray) -> int:
    """The sum of all defects in full turns."""
    return round(defects(points, triangles).sum() / (2 * np.pi))
