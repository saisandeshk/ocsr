from collections.abc import Callable


class Journal:
    """What a program has done so far, so that it can start again and go
    on where it was."""

    def __init__(self, entries: list[tuple[str, object]]):
        """entries: the pairs (name, result) of earlier starts,
        to which new ones are added."""
        self.entries = entries
        self.place = 0

    def step(self, name: str, do: Callable[[], object]) -> object:
        """The result of the next step: looked up if it was done before,
        and otherwise done and written down."""
        if self.place < len(self.entries):
            known, result = self.entries[self.place]
            if known != name:
                raise ValueError(
                    f"step {self.place + 1} is {name!r}, and the journal has {known!r}"
                )
        else:
            result = do()
            self.entries.append((name, result))
        self.place += 1
        return result
