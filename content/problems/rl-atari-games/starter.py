import numpy as np


def gray(frame: np.ndarray) -> np.ndarray:
    """The brightness of a picture, (H, W, 3), as the eye sees it: (H, W), uint8."""
    ...


def shrink(image: np.ndarray, k: int) -> np.ndarray:
    """The means of the blocks of k by k pixels of an image, (H, W):
    (H / k, W / k), uint8."""
    ...


class Eyes:
    """Remembers the last n pictures of a game, gray and k times smaller."""

    def __init__(self, n: int, k: int):
        ...

    def start(self, frame: np.ndarray) -> np.ndarray:
        """A new game: n times its first picture, (n, H / k, W / k)."""
        ...

    def see(self, before: np.ndarray, frame: np.ndarray) -> np.ndarray:
        """The memory, (n, H / k, W / k), after two more pictures of the machine,
        the oldest first."""
        ...
