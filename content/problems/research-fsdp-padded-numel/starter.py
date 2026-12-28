import numpy as np


def flatten_and_shard(tensors: list[np.ndarray], world: int) -> np.ndarray:
    """All numbers of the tensors in one row, filled up with zeros and cut into shards
    of equal length.

    tensors: arrays of any shapes. Returns (world, s), a row for each GPU.
    """
    ...


def rebuild(shards: np.ndarray, shapes: list[tuple[int, ...]]) -> list[np.ndarray]:
    """The tensors with these shapes, in order,
    from the shards of all GPUs, (world, s)."""
    ...
