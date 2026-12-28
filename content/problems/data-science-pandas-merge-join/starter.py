from collections.abc import Hashable, Sequence

import numpy as np


def left_join(
    left: Sequence[Hashable], right: Sequence[Hashable], once: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Which row of the left table goes with which of the right one (or -1),
    for each row of the result."""
    ...
