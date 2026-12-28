import numpy as np


def gray(frame: np.ndarray) -> np.ndarray:
    """The brightness of a picture, (H, W, 3), as the eye sees it: (H, W), uint8."""
    return np.round(frame @ np.array([0.299, 0.587, 0.114])).astype(np.uint8)


def shrink(image: np.ndarray, k: int) -> np.ndarray:
    """The means of the blocks of k by k pixels of an image, (H, W):
    (H / k, W / k), uint8."""
    H, W = image.shape
    return np.round(image.reshape(H // k, k, W // k, k).mean(axis=(1, 3))).astype(
        np.uint8
    )


class Eyes:
    """Remembers the last n pictures of a game, gray and k times smaller."""

    def __init__(self, n: int, k: int):
        self.n, self.k = n, k
        self.pictures: list[np.ndarray] = []

    def start(self, frame: np.ndarray) -> np.ndarray:
        """A new game: n times its first picture, (n, H / k, W / k)."""
        self.pictures = [shrink(gray(frame), self.k)] * self.n
        return np.stack(self.pictures)

    def see(self, before: np.ndarray, frame: np.ndarray) -> np.ndarray:
        """The memory, (n, H / k, W / k), after two more pictures of the machine,
        the oldest first."""
        both = np.maximum(before, frame)
        self.pictures = [*self.pictures[1:], shrink(gray(both), self.k)]
        return np.stack(self.pictures)
