from collections import Counter
from collections.abc import Hashable, Iterable


def class_ids(labels: Iterable[str]) -> dict[str, int]:
    """A number from 0 on for each different label, in alphabetical order."""
    ...


def unique(items: Iterable[Hashable]) -> list[Hashable]:
    """The different items in the order in which they first appear."""
    ...


def vocabulary(words: Iterable[str], size: int) -> dict[str, int]:
    """A number from 0 on for each of the `size` most frequent words,
    equally frequent ones in alphabetical order."""
    ...
