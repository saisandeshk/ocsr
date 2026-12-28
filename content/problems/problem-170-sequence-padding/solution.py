import numpy as np


def pad_batch(
    sequences: list[list[int]], pad_value: int = 0, side: str = "right"
) -> tuple[np.ndarray, np.ndarray]:
    """The texts as one array (B, T), filled up with pad_value,
    and their lengths (B,)."""
    lengths = np.array([len(sequence) for sequence in sequences], dtype=int)
    padded = np.full((len(sequences), lengths.max(initial=0)), pad_value)
    padded[real_mask(lengths, padded.shape[1], side)] = [
        token for sequence in sequences for token in sequence
    ]
    return padded, lengths


def real_mask(lengths: np.ndarray, width: int, side: str = "right") -> np.ndarray:
    """True where a real token stands. lengths (B,). Returns (B, width)."""
    if side == "right":
        return np.arange(width) < lengths[:, None]
    return np.arange(width) >= width - lengths[:, None]


def positions(lengths: np.ndarray, width: int, side: str = "right") -> np.ndarray:
    """The place of each token in its own text, 0 for filler.

    lengths (B,). Returns (B, width).
    """
    first = 0 if side == "right" else width - lengths[:, None]
    return np.where(real_mask(lengths, width, side), np.arange(width) - first, 0)
