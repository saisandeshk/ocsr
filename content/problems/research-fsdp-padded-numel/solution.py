import math

import numpy as np


def flatten_and_shard(tensors: list[np.ndarray], world: int) -> np.ndarray:
    """All numbers of the tensors in one row, filled up with zeros and cut into shards
    of equal length.

    tensors: arrays of any shapes. Returns (world, s), a row for each GPU.
    """
    flat = np.concatenate([np.ravel(t) for t in tensors])
    s = (len(flat) + world - 1) // world
    shards = np.zeros((world, s), dtype=flat.dtype)
    shards.reshape(-1)[: len(flat)] = flat
    return shards


def rebuild(shards: np.ndarray, shapes: list[tuple[int, ...]]) -> list[np.ndarray]:
    """The tensors with these shapes, in order,
    from the shards of all GPUs, (world, s)."""
    flat, tensors, at = shards.ravel(), [], 0
    for shape in shapes:
        size = math.prod(shape)
        tensors.append(flat[at : at + size].reshape(shape))
        at += size
    return tensors
