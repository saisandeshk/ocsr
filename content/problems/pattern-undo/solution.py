from collections.abc import Iterator
from contextlib import contextmanager
from typing import NamedTuple


class Editor:
    """A text whose changes can be taken back and done again."""

    def __init__(self, text: str = ""):
        self.text = text
        self.done: list[list[Change]] = []
        self.undone: list[list[Change]] = []
        self.block: list[Change] | None = None
        self.is_open = False

    def replace(self, start: int, end: int, new: str) -> None:
        """Replaces the letters from start to end with a new text."""
        if not 0 <= start <= end <= len(self.text):
            raise ValueError(f"{start} to {end} is not within the text")
        change = Change(start, self.text[start:end], new)
        if change.old == new:
            return
        self._apply(change)
        if self.block is not None:
            self.block.append(change)
        elif self.is_open and self._goes_on(change):
            last = self.done[-1][0]
            self.done[-1] = [Change(last.start, "", last.new + new)]
        else:
            self._remember([change])
            self.is_open = True

    def undo(self) -> bool:
        """Takes back the last step, and says whether there was one."""
        self.is_open = False
        if not self.done:
            return False
        self.undone.append(self.done.pop())
        self._take_back(self.undone[-1])
        return True

    def redo(self) -> bool:
        """Does the step again that was taken back last, if there is one."""
        self.is_open = False
        if not self.undone:
            return False
        self.done.append(self.undone.pop())
        for change in self.done[-1]:
            self._apply(change)
        return True

    @contextmanager
    def together(self) -> Iterator[None]:
        """Makes one step of all changes in the block, or none if it fails."""
        if self.block is not None:
            yield
            return
        self.block, self.is_open = [], False
        try:
            yield
        except BaseException:
            self._take_back(self.block)
            self.block = None
            raise
        step, self.block = self.block, None
        if step:
            self._remember(step)

    def _apply(self, change):
        end = change.start + len(change.old)
        self.text = self.text[: change.start] + change.new + self.text[end:]

    def _take_back(self, step):
        for change in reversed(step):
            self._apply(Change(change.start, change.new, change.old))

    def _remember(self, step):
        self.done.append(step)
        self.undone.clear()

    def _goes_on(self, change):
        """Whether an insertion belongs to the word of the last step."""
        last = self.done[-1][0]
        at_its_end = change.start == last.start + len(last.new)
        return not change.old and not last.old and at_its_end and last.new[-1] != " "


class Change(NamedTuple):
    """At which place, what was there before, and what is there now."""

    start: int
    old: str
    new: str
