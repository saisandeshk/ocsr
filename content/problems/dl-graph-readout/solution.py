from typing import Literal

import numpy as np


def collate(
    graphs: list[tuple[np.ndarray, np.ndarray]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One graph made of many: features (N, D), edges (E, 2),
    and the owner of each node (N,)."""
    sizes = [len(x) for x, _ in graphs]
    before = np.cumsum([0, *sizes[:-1]])
    x = np.concatenate([x for x, _ in graphs])
    edges = np.concatenate([edges + start for (_, edges), start in zip(graphs, before)])
    return x, edges, np.repeat(np.arange(len(graphs)), sizes)


def readout(
    h: np.ndarray, owner: np.ndarray, G: int, how: Literal["sum", "mean", "max"]
) -> np.ndarray:
    """One row for each of G graphs, (G, D), from the features h of all nodes, (N, D),
    and their owners, (N,)."""
    count = np.bincount(owner, minlength=G)[:, None]
    if how == "max":
        out = np.full((G, h.shape[1]), -np.inf)
        np.maximum.at(out, owner, h)
        return np.where(count > 0, out, 0)
    out = np.zeros((G, h.shape[1]))
    np.add.at(out, owner, h)
    return out / np.maximum(count, 1) if how == "mean" else out
