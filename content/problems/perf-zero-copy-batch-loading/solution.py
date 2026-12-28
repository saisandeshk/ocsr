from pathlib import Path

import numpy as np


def batch(
    path: str | Path, starts: np.ndarray, length: int
) -> tuple[np.ndarray, np.ndarray]:
    """Pieces of a file of uint16 tokens, and what comes one token later.

    starts: (B,). Both results: int64, (B, length).
    """
    tokens = np.memmap(path, dtype=np.uint16, mode="r")
    pieces = tokens[np.asarray(starts)[:, None] + np.arange(length + 1)].astype(
        np.int64
    )
    return pieces[:, :-1], pieces[:, 1:]


def random_starts(
    path: str | Path, batch_size: int, length: int, rng: np.random.Generator
) -> np.ndarray:
    """Where pieces begin that lie in the file completely, with the token after them.

    (batch_size,)
    """
    tokens = Path(path).stat().st_size // 2
    return rng.integers(0, tokens - length, size=batch_size)
