import math
from collections import deque

import numpy as np


def wavenet_receptive_field(dilations: list[int], kernel: int = 2) -> int:
    """How many input values one output depends on,
    for a stack of causal layers with these dilations."""
    ...


class Stream:
    """A stack of dilated layers that takes a sound value by value."""

    def __init__(self, weights: np.ndarray, dilations: list[int]):
        """weights: (L, 2), for each layer the weight of the present input
        and of the one `dilation` steps back."""
        ...

    def push(self, x: float) -> float:
        """The output of the last layer for the next value of the sound."""
        ...
