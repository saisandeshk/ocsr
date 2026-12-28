import numpy as np


def tree_sum(x: np.ndarray, block: int) -> tuple[np.float32, int]:
    """The sum of (N,) float32 numbers, added in blocks,
    and how many launches that takes."""
    ...


# Ready to use:


def chain_sum(x: np.ndarray) -> np.float32:
    """The sum of (N,) numbers, one after the other in float32."""
    return np.cumsum(x, dtype=np.float32)[-1]
