def vocabulary_for(words: list[str], coverage: float) -> list[str]:
    """The shortest list of words that covers at least the share coverage of all
    places in words.

    The most frequent word comes first.
    Equally frequent ones come in alphabetical order.
    """
    ...


def unknown_share(words: list[str], vocabulary: list[str]) -> float:
    """The share of the places in words whose word is not in the vocabulary."""
    ...
