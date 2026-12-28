import numpy as np


def pack(
    texts: list[list[int]], length: int, pad: int = 0
) -> tuple[np.ndarray, np.ndarray]:
    """The tokens in rows of this length, (R, length),
    and which text each one belongs to (-1 for padding)."""
    ...


def positions(owner: np.ndarray) -> np.ndarray:
    """The place of each token in its own text, counted from 0, (R, length).

    Padding has 0.
    """
    ...


def visible(owner: np.ndarray) -> np.ndarray:
    """Which tokens each one may look at: those of its own text up to itself.

    Booleans, (R, length, length).
    """
    ...
