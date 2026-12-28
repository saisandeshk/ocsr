import numpy as np


class Sender:
    """Sends the k largest entries of a gradient,
    and keeps the rest for the next time."""

    def __init__(self, size: int, k: int):
        """For gradients with `size` entries."""
        self.k = k
        self.rest = np.zeros(size)

    def send(self, gradient: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The places, in increasing order, and the values of what is sent.

        gradient: (size,).
        """
        waiting = self.rest + gradient
        places = np.sort(np.argsort(-np.abs(waiting), kind="stable")[: self.k])
        values = waiting[places]
        waiting[places] = 0
        self.rest = waiting
        return places, values


def mean_of(messages: list[tuple[np.ndarray, np.ndarray]], size: int) -> np.ndarray:
    """The mean over all cards, (size,). What a card did not send counts as 0."""
    total = np.zeros(size)
    for places, values in messages:
        total[places] += values
    return total / len(messages)
