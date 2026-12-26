"""The words that a book uses most."""

import re
import sys
from pathlib import Path


def words(text):
    """The words of a text, in their order and in small letters."""
    return re.findall(r"[a-z]+(?:'[a-z]+)*", text.lower())


def count(words):
    """How often each word occurs: {"the": 2, "cat": 1}"""
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return counts


def most(counts, n):
    """The n most frequent words, as pairs: [("the", 2), ("cat", 1)]"""
    return sorted(counts.items(), key=lambda pair: (pair[1], pair[0]), reverse=True)[:n]


if __name__ == "__main__":
    here = Path(__file__).parent
    file = sys.argv[1] if len(sys.argv) > 1 else here / "book.txt"
    text = Path(file).read_text(encoding="utf-8")
    for word, n in most(count(words(text)), 10):
        print(f"{n:6} {word}")
