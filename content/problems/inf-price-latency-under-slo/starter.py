import math
from collections import deque

import numpy as np


def servers(
    load: np.ndarray, each: float, target: float, patience: int, least: int = 1
) -> np.ndarray:
    """How many servers run in each minute, (T,):
    the largest need of the last patience minutes. load: (T,)."""
    ...
