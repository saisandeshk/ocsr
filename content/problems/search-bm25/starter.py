import math
import re
from collections import Counter, defaultdict


class Search:
    """An inverted index, with the best texts for a query by BM25."""

    def __init__(self, texts: list[str], k: float = 1.2, b: float = 0.75):
        ...

    def best(self, query: str, count: int = 10) -> list[tuple[int, float]]:
        """The best texts for the query as pairs (number, score), best first."""
        ...


# Ready to use:


def words(text: str) -> list[str]:
    """The words of a text in small letters."""
    return re.findall(r"\w+", text.lower())
