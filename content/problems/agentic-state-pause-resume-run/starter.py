from collections.abc import Callable


class Journal:
    """What a program has done so far, so that it can start again and go
    on where it was."""

    def __init__(self, entries: list[tuple[str, object]]):
        """entries: the pairs (name, result) of earlier starts,
        to which new ones are added."""
        ...

    def step(self, name: str, do: Callable[[], object]) -> object:
        """The result of the next step: looked up if it was done before,
        and otherwise done and written down."""
        ...
