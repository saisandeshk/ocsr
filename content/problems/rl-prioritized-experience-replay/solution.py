import numpy as np


class Priorities:
    """A priority for each step, from which one can draw.

    A tree of sums makes it fast.
    """

    def __init__(self, size: int):
        """Room for `size` steps, a power of two, all with the priority 0."""
        self.size = size
        self.used = 0  # steps with a priority above 0
        self.sums = [0.0] * (
            2 * size
        )  # the root is at 1, the children of k at 2k and 2k + 1

    @property
    def total(self) -> float:
        """The sum of all priorities."""
        return self.sums[1]

    def set(self, i: int, priority: float) -> None:
        """Gives step i a priority of at least 0."""
        k = i + self.size
        before, self.sums[k] = self.sums[k], float(priority)
        self.used += int(self.sums[k] > 0) - int(before > 0)
        while k > 1:
            k //= 2
            self.sums[k] = self.sums[2 * k] + self.sums[2 * k + 1]

    def find(self, x: float) -> int:
        """The first step at which the running sum of the priorities
        is greater than x."""
        k = 1
        while k < self.size:
            left, right = self.sums[2 * k], self.sums[2 * k + 1]
            if x < left or right == 0:
                k = 2 * k
            else:
                x -= left
                k = 2 * k + 1
        return k - self.size

    def sample(
        self, n: int, beta: float, rng: np.random.Generator
    ) -> tuple[np.ndarray, np.ndarray]:
        """n steps, drawn by priority, and the weights that take this
        back, (n,) each."""
        steps = np.array([self.find(x) for x in rng.random(n) * self.total])
        share = np.array([self.sums[self.size + i] for i in steps]) / self.total
        return steps, (self.used * share) ** -beta
