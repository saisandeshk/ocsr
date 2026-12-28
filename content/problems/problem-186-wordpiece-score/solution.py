from collections import Counter


def split(word: str) -> tuple[str, ...]:
    return (word[0], *("##" + letter for letter in word[1:]))


def _count(words: dict[tuple[str, ...], int]) -> tuple[Counter, Counter]:
    """How often each piece and each pair of neighbors appears."""
    pieces, pairs = Counter(), Counter()
    for word, times in words.items():
        for piece in word:
            pieces[piece] += times
        for pair in zip(word, word[1:]):
            pairs[pair] += times
    return pieces, pairs


def pair_scores(words: dict[tuple[str, ...], int]) -> dict[tuple[str, str], float]:
    """The score of each pair of neighbors: how often it appears,
    divided by the counts of both parts.

    words: from a word, as a tuple of pieces, to the number of times that it appears.
    """
    pieces, pairs = _count(words)
    return {
        (a, b): together / (pieces[a] * pieces[b]) for (a, b), together in pairs.items()
    }


def next_piece(words: dict[tuple[str, ...], int]) -> str:
    """The piece that the pair with the highest score makes."""
    scores, (_, pairs) = pair_scores(words), _count(words)
    a, b = min(scores, key=lambda pair: (-scores[pair], -pairs[pair], pair))
    return a + b.removeprefix("##")
