import numpy as np


def hand(angles: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """Where the hand is, (2,), for an arm with these angles, (n,),
    and lengths, (n,)."""
    ...


def jacobian(angles: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """How the hand moves, (2, n), if each of the joints turns a little."""
    ...


def reach(
    target: np.ndarray,
    angles: np.ndarray,
    lengths: np.ndarray,
    steps: int,
    damping: float,
) -> np.ndarray:
    """The angles, (n,), after so many small turns that bring the hand toward
    the target, (2,)."""
    ...
