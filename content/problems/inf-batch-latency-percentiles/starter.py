import math
from collections import Counter


class Times:
    """A histogram of times whose boxes grow by a constant factor.

    It can be merged with others.
    """

    def __init__(self, growth: float = 1.05):
        ...

    def add(self, seconds: float) -> None:
        """Counts one time in the box that ends at growth ** k,
        with the smallest k that is large enough."""
        ...

    def merge(self, other: "Times") -> None:
        """Adds the counts of another histogram with the same growth."""
        ...

    def percentile(self, q: float) -> float:
        """The end of the first box at which at least q percent of all
        times are counted."""
        ...
