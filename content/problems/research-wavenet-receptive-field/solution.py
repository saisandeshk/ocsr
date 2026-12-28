import math
from collections import deque

import numpy as np


def wavenet_receptive_field(dilations: list[int], kernel: int = 2) -> int:
    """How many input values one output depends on,
    for a stack of causal layers with these dilations."""
    return 1 + (kernel - 1) * sum(dilations)


class Stream:
    """A stack of dilated layers that takes a sound value by value."""

    def __init__(self, weights: np.ndarray, dilations: list[int]):
        """weights: (L, 2), for each layer the weight of the present input
        and of the one `dilation` steps back."""
        self.weights = [(float(a), float(b)) for a, b in weights]
        self.queues = [deque([0.0] * d, maxlen=d) for d in dilations]

    def push(self, x: float) -> float:
        """The output of the last layer for the next value of the sound."""
        for (a, b), queue in zip(self.weights, self.queues):
            old = queue[0]
            queue.append(x)
            x = math.tanh(a * x + b * old)
        return x
