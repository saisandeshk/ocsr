class History:
    """Series of numbers, each with a name, and questions about them."""

    def __init__(self):
        ...

    def log(self, name: str, value: float) -> None:
        """Adds a value to the series of this name."""
        ...

    def last(self, name: str) -> float:
        """The value that was added last."""
        ...

    def best(self, name: str, mode: str = "min") -> tuple[int, float]:
        """The step and the value of the smallest one, or with "max" of the largest.

        The first of equal ones.
        """
        ...

    def names(self) -> list[str]:
        """The names, in the order in which they first came up."""
        ...
