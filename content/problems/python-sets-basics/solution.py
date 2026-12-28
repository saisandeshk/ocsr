from collections import Counter
from collections.abc import Hashable, Iterable


def class_ids(labels: Iterable[str]) -> dict[str, int]:
    """A number from 0 on for each different label, in alphabetical order."""
    return {label: number for number, label in enumerate(sorted(set(labels)))}


def unique(items: Iterable[Hashable]) -> list[Hashable]:
    """The different items in the order in which they first appear."""
    return list(dict.fromkeys(items))


def vocabulary(words: Iterable[str], size: int) -> dict[str, int]:
    """A number from 0 on for each of the `size` most frequent words,
    equally frequent ones in alphabetical order."""
    counts = Counter(words)
    ranked = sorted(counts, key=lambda word: (-counts[word], word))
    return {word: number for number, word in enumerate(ranked[:size])}
