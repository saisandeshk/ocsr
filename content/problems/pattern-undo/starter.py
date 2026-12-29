from collections.abc import Iterator
from contextlib import contextmanager
from typing import NamedTuple


class Editor:
    """A text whose changes can be taken back and done again."""

    def __init__(self, text: str = ""):
        ...

    def replace(self, start: int, end: int, new: str) -> None:
        """Replaces the letters from start to end with a new text."""
        ...

    def undo(self) -> bool:
        """Takes back the last step, and says whether there was one."""
        ...

    def redo(self) -> bool:
        """Does the step again that was taken back last, if there is one."""
        ...

    @contextmanager
    def together(self) -> Iterator[None]:
        """Makes one step of all changes in the block, or none if it fails."""
        ...
