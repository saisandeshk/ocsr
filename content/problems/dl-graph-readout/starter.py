from typing import Literal

import numpy as np


def collate(
    graphs: list[tuple[np.ndarray, np.ndarray]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One graph made of many: features (N, D), edges (E, 2),
    and the owner of each node (N,)."""
    ...


def readout(
    h: np.ndarray, owner: np.ndarray, G: int, how: Literal["sum", "mean", "max"]
) -> np.ndarray:
    """One row for each of G graphs, (G, D), from the features h of all nodes, (N, D),
    and their owners, (N,)."""
    ...
