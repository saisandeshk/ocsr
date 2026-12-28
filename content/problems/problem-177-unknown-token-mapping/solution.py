from collections import Counter


def vocabulary_for(words: list[str], coverage: float) -> list[str]:
    """The shortest list of words that covers at least the share coverage of all
    places in words.

    The most frequent word comes first.
    Equally frequent ones come in alphabetical order.
    """
    counts = Counter(words)
    vocabulary, covered = [], 0
    for word in sorted(counts, key=lambda w: (-counts[w], w)):
        if covered / len(words) >= coverage:
            break
        vocabulary.append(word)
        covered += counts[word]
    return vocabulary


def unknown_share(words: list[str], vocabulary: list[str]) -> float:
    """The share of the places in words whose word is not in the vocabulary."""
    if not words:
        return 0.0
    known = set(vocabulary)
    return sum(word not in known for word in words) / len(words)
