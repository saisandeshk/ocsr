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
    a, b = pair
    counts = Counter(counts)
    out, i = [], 0
    while i < len(word):
        if word[i : i + 2] != [a, b]:
            out.append(word[i])
            i += 1
            continue
        counts[a, b] -= 1
        if out:  # the left neighbor may be a piece that was glued a moment ago
            counts[out[-1], a] -= 1
            counts[out[-1], a + b] += 1
        if i + 2 < len(word):
            counts[b, word[i + 2]] -= 1
            counts[a + b, word[i + 2]] += 1
        out.append(a + b)
        i += 2
    return out, {p: n for p, n in counts.items() if n}
