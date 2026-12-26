"""Writes in the manner of a book.

Each letter is drawn from those that came next in the book at such a place.
"""

import random
import sys
from pathlib import Path


def learn(text, n):
    """For every n letters that stand together: the letters that came after them, as often
    as they came. learn("banana", 2) is {"ba": ["n"], "an": ["a", "a"], "na": ["n"]}."""
    after = {}
    for i in range(len(text) - n):
        if text[i + n] not in after.setdefault(text[i : i + n], []):
            after[text[i : i + n]].append(text[i + n])
    return after


def write(after, start, length, dice=random):
    """Goes on from start until there are length letters, or nothing ever came next."""
    n = len(start)
    while len(start) < length and start[-n:] in after:
        start += dice.choice(after[start[-n:]])
    return start


def unknown(after, text, n):
    """How much of a text is impossible for it: the share of letters that never came next
    at such a place in the book."""
    places = range(len(text) - n)
    return sum(text[i + n] not in after.get(text[i : i + n], []) for i in places) / len(places)


if __name__ == "__main__":
    here = Path(__file__).parent
    file = sys.argv[1] if len(sys.argv) > 1 else here / "book.txt"
    book = Path(file).read_text(encoding="utf-8")
    cut = len(book) * 9 // 10
    known, new = book[:cut], book[cut:]
    for n in 1, 2, 4, 6:
        after = learn(known, n)
        lost = unknown(after, new, n)
        print(f"=== It looks back {n}. Impossible for it on new pages: {lost:.0%}")
        print(write(after, known[:n], 300), "\n")
