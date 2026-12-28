from collections import Counter


def get_pair_frequencies(corpus: list[list[str]]) -> Counter:
    """How often each two pieces are neighbors, in all words together.

    Keys: (first, second).
    """
    return Counter(pair for word in corpus for pair in zip(word, word[1:]))


def merge_pair(corpus: list[list[str]], pair: tuple[str, str]) -> list[list[str]]:
    """The corpus with the pair glued together wherever it appears, from left to right.

    A new one.
    """
    merged = []
    for word in corpus:
        new, i = [], 0
        while i < len(word):
            glue = tuple(word[i : i + 2]) == pair
            new.append(pair[0] + pair[1] if glue else word[i])
            i += 2 if glue else 1
        merged.append(new)
    return merged


def bpe_single_merge_step(
    corpus: list[list[str]],
) -> tuple[list[list[str]], tuple[str, str]]:
    """Merges the most frequent pair, of equal ones the last in the alphabet.

    Returns (new_corpus, pair).
    """
    counts = get_pair_frequencies(corpus)
    pair = max(counts, key=lambda p: (counts[p], p))
    return merge_pair(corpus, pair), pair
