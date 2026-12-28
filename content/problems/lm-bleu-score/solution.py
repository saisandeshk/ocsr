import math
from collections import Counter


def matches(candidate: list[str], reference: list[str], n: int) -> tuple[int, int]:
    """How many pieces of n words of the candidate stand in the reference too,
    and how many it has."""
    ours, theirs = pieces(candidate, n), pieces(reference, n)
    return (ours & theirs).total(), ours.total()


def pieces(words: list[str], n: int) -> Counter:
    return Counter(tuple(words[i : i + n]) for i in range(len(words) - n + 1))


def bleu(
    candidates: list[list[str]], references: list[list[str]], max_n: int = 4
) -> float:
    """The BLEU score of a collection of sentences, each with one reference."""
    logs = 0.0
    for n in range(1, max_n + 1):
        counts = [matches(c, r, n) for c, r in zip(candidates, references)]
        hits, total = sum(h for h, _ in counts), sum(t for _, t in counts)
        if hits == 0:
            return 0.0
        logs += math.log(hits / total)
    ours, theirs = sum(map(len, candidates)), sum(map(len, references))
    return min(1.0, math.exp(1 - theirs / ours)) * math.exp(logs / max_n)
