import numpy as np


def pad_batch(
    sequences: list[list[int]], pad_value: int = 0, side: str = "right"
) -> tuple[np.ndarray, np.ndarray]:
    """The texts as one array (B, T), filled up with pad_value,
    and their lengths (B,)."""
    ...


def real_mask(lengths: np.ndarray, width: int, side: str = "right") -> np.ndarray:
    """True where a real token stands. lengths (B,). Returns (B, width)."""
    ...


def positions(lengths: np.ndarray, width: int, side: str = "right") -> np.ndarray:
    """The place of each token in its own text, 0 for filler.

    lengths (B,). Returns (B, width).
    """
    ...
