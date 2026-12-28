from collections import Counter


def count_pairs(words: list[list[str]]) -> dict[tuple[str, str], int]:
    counts = Counter()
    for word in words:
        counts.update(zip(word, word[1:]))
    return dict(counts)


def merge_and_update(
    word: list[str], counts: dict[tuple[str, str], int], pair: tuple[str, str]
) -> tuple[list[str], dict[tuple[str, str], int]]:
    """The word with the pair glued together, and the counts of the corpus as they
    are after that.

    counts holds the pairs of the whole corpus, of which word is one word.
    """
    ...
