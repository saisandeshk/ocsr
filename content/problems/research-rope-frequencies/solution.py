import numpy as np


def speeds(dim: int, base: float = 10000.0) -> np.ndarray:
    """By how much each pair of numbers turns for each word, in radians, (dim / 2,).

    The fastest comes first.
    """
    return base ** (-2 * np.arange(dim // 2) / dim)


def read_place(angles: np.ndarray, dim: int, base: float = 10000.0) -> int:
    """The place of a word from where all of its hands point, (dim / 2,),
    each up to 0.2 off."""
    turn = 2 * np.pi
    speed = speeds(dim, base)
    slowest = angles[-1] - turn if angles[-1] > 0.95 * turn else angles[-1]
    place = slowest / speed[-1]
    for angle, w in zip(angles[-2::-1], speed[-2::-1]):
        turns = np.round((place * w - angle) / turn)
        place = (angle + turns * turn) / w
    return int(np.round(place))
