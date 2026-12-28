import numpy as np


def mu_law_encode(x: np.ndarray, mu: float = 255) -> np.ndarray:
    """Sound from -1 to 1 with its quiet values stretched, again from -1 to 1.

    Any shape.
    """
    ...


def mu_law_decode(y: np.ndarray, mu: float = 255) -> np.ndarray:
    """The sound that mu_law_encode has made y from. Any shape."""
    ...


def to_codes(x: np.ndarray, mu: int = 255) -> np.ndarray:
    """A whole number from 0 to mu for each value of a sound from -1 to 1. Any shape."""
    ...


def from_codes(codes: np.ndarray, mu: int = 255) -> np.ndarray:
    """The sound that the codes stand for. Any shape."""
    ...
