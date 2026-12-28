from collections import Counter


def get_pair_frequencies(corpus: list[list[str]]) -> Counter:
    """How often each two pieces are neighbors, in all words together.

    Keys: (first, second).
    """
    ...


def merge_pair(corpus: list[list[str]], pair: tuple[str, str]) -> list[list[str]]:
    """The corpus with the pair glued together wherever it appears, from left to right.

    A new one.
    """
    ...


def bpe_single_merge_step(
    corpus: list[list[str]],
) -> tuple[list[list[str]], tuple[str, str]]:
    """Merges the most frequent pair, of equal ones the last in the alphabet.

    Returns (new_corpus, pair).
    """
    ...
