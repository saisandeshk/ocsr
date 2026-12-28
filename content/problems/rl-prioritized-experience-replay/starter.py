import numpy as np


class Priorities:
    """A priority for each step, from which one can draw.

    A tree of sums makes it fast.
    """

    def __init__(self, size: int):
        """Room for `size` steps, a power of two, all with the priority 0."""
        ...

    @property
    def total(self) -> float:
        """The sum of all priorities."""
        ...

    def set(self, i: int, priority: float) -> None:
        """Gives step i a priority of at least 0."""
        ...

    def find(self, x: float) -> int:
        """The first step at which the running sum of the priorities
        is greater than x."""
        ...

    def sample(
        self, n: int, beta: float, rng: np.random.Generator
    ) -> tuple[np.ndarray, np.ndarray]:
        """n steps, drawn by priority, and the weights that take this
        back, (n,) each."""
        ...
