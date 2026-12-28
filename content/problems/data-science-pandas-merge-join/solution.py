from collections.abc import Hashable, Sequence

import numpy as np


def left_join(
    left: Sequence[Hashable], right: Sequence[Hashable], once: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Which row of the left table goes with which of the right one (or -1),
    for each row of the result."""
    rows: dict = {}
    for j, key in enumerate(right):
        if once and key in rows:
            raise ValueError(
                f"the key {key!r} stands more than once in the right table"
            )
        rows.setdefault(key, []).append(j)
    pairs = [(i, j) for i, key in enumerate(left) for j in rows.get(key, [-1])]
    i, j = np.array(pairs, dtype=int).reshape(-1, 2).T
    return i, j
