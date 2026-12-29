import math
import re
from collections import Counter, defaultdict


class Search:
    """An inverted index, with the best texts for a query by BM25."""

    def __init__(self, texts: list[str], k: float = 1.2, b: float = 0.75):
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)
        lengths = []
        for number, text in enumerate(texts):
            found = words(text)
            lengths.append(len(found))
            for word, times in Counter(found).items():
                self.postings[word][number] = times
        mean = sum(lengths) / len(lengths)
        self.k = k
        self.damping = [k * (1 - b + b * length / mean) for length in lengths]

    def best(self, query: str, count: int = 10) -> list[tuple[int, float]]:
        """The best texts for the query as pairs (number, score), best first."""
        scores: dict[int, float] = defaultdict(float)
        for word in words(query):
            found = self.postings.get(word, {})
            n = len(found)
            rare = math.log(1 + (len(self.damping) - n + 0.5) / (n + 0.5))
            for number, f in found.items():
                scores[number] += rare * f * (self.k + 1) / (f + self.damping[number])
        return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))[:count]


# Ready to use:


def words(text: str) -> list[str]:
    """The words of a text in small letters."""
    return re.findall(r"\w+", text.lower())
