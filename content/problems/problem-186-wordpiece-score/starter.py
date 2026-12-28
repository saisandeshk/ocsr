from collections import Counter


def split(word: str) -> tuple[str, ...]:
    return (word[0], *("##" + letter for letter in word[1:]))


def pair_scores(words: dict[tuple[str, ...], int]) -> dict[tuple[str, str], float]:
    """The score of each pair of neighbors: how often it appears,
    divided by the counts of both parts.

    words: from a word, as a tuple of pieces, to the number of times that it appears.
    """
    ...


def next_piece(words: dict[tuple[str, ...], int]) -> str:
    """The piece that the pair with the highest score makes."""
    ...
