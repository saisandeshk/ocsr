import numpy as np


class WeightAverage:
    """A running mean of the weights of a network: a plain one at first,
    then one that forgets."""

    def __init__(self, decay: float):
        """An average without any weights yet.

        decay: how much of it stays in an update, at most.
        """
        self.decay = decay
        self.updates = 0
        self.mean: list[np.ndarray] = []

    def update(self, weights: list[np.ndarray]) -> None:
        """Takes in the weights after one more step of the training."""
        self.updates += 1
        if self.updates == 1:
            self.mean = [w.copy() for w in weights]
            return
        d = min(self.decay, (self.updates - 1) / self.updates)
        self.mean = [
            d * m + (1 - d) * w for m, w in zip(self.mean, weights, strict=True)
        ]

    def average(self) -> list[np.ndarray]:
        """The averaged weights, in new arrays. A ValueError before the first update."""
        if not self.updates:
            raise ValueError("there are no weights to average yet")
        return [m.copy() for m in self.mean]
