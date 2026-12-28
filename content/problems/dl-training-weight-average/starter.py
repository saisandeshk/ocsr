import numpy as np


class WeightAverage:
    """A running mean of the weights of a network: a plain one at first,
    then one that forgets."""

    def __init__(self, decay: float):
        """An average without any weights yet.

        decay: how much of it stays in an update, at most.
        """
        ...

    def update(self, weights: list[np.ndarray]) -> None:
        """Takes in the weights after one more step of the training."""
        ...

    def average(self) -> list[np.ndarray]:
        """The averaged weights, in new arrays. A ValueError before the first update."""
        ...
