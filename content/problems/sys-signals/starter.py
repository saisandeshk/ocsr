from collections.abc import Callable


class Process:
    """What the kernel knows about the signals of one process."""

    def __init__(self) -> None:
        self.pending: set[int] = set()
        self.ended: int | None = None
        ...

    def handle(self, signal: int, action: "Callable[[Process], None] | str") -> None:
        """action: a function of the process, "ignore" or "default" """
        ...

    def send(self, signal: int) -> None:
        ...

    def mask(self, signals: set[int]) -> set[int]:
        """
        signals: all signals that are blocked from now on
        returns: the ones that were blocked before
        """
        ...
