import math
from collections import Counter


class Times:
    """A histogram of times whose boxes grow by a constant factor.

    It can be merged with others.
    """

    def __init__(self, growth: float = 1.05):
        self.growth = growth
        self.boxes: Counter[int] = Counter()

    def add(self, seconds: float) -> None:
        """Counts one time in the box that ends at growth ** k,
        with the smallest k that is large enough."""
        self.boxes[math.ceil(math.log(seconds, self.growth))] += 1

    def merge(self, other: "Times") -> None:
        """Adds the counts of another histogram with the same growth."""
        if other.growth != self.growth:
            raise ValueError("the boxes of the two are not the same")
        self.boxes.update(other.boxes)

    def percentile(self, q: float) -> float:
        """The end of the first box at which at least q percent of all
        times are counted."""
        total, counted = sum(self.boxes.values()), 0
        for k in sorted(self.boxes):
            counted += self.boxes[k]
            if counted * 100 >= q * total:
                return self.growth**k
        raise ValueError("no time was counted")
