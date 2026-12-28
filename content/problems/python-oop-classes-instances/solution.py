class History:
    """Series of numbers, each with a name, and questions about them."""

    def __init__(self):
        self.series: dict[str, list[float]] = {}

    def log(self, name: str, value: float) -> None:
        """Adds a value to the series of this name."""
        self.series.setdefault(name, []).append(value)

    def last(self, name: str) -> float:
        """The value that was added last."""
        return self.series[name][-1]

    def best(self, name: str, mode: str = "min") -> tuple[int, float]:
        """The step and the value of the smallest one, or with "max" of the largest.

        The first of equal ones.
        """
        if mode not in ("min", "max"):
            raise ValueError(f'mode is {mode!r}, and can be "min" or "max"')
        choose = min if mode == "min" else max
        return choose(enumerate(self.series[name]), key=lambda pair: pair[1])

    def names(self) -> list[str]:
        """The names, in the order in which they first came up."""
        return list(self.series)
