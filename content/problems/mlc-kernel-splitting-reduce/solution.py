import numpy as np


def tree_sum(x: np.ndarray, block: int) -> tuple[np.float32, int]:
    """The sum of (N,) float32 numbers, added in blocks,
    and how many launches that takes."""
    x, launches = np.asarray(x, dtype=np.float32), 0
    while len(x) > 1:
        rows = -(-len(x) // block)
        blocks = np.zeros(rows * block, dtype=np.float32)
        blocks[: len(x)] = x
        blocks = blocks.reshape(rows, block)
        x = blocks[:, 0].copy()
        for k in range(1, block):
            x += blocks[:, k]
        launches += 1
    return (x[0] if len(x) else np.float32(0)), launches


# Ready to use:


def chain_sum(x: np.ndarray) -> np.float32:
    """The sum of (N,) numbers, one after the other in float32."""
    return np.cumsum(x, dtype=np.float32)[-1]
