"""A dictionary made by hand: it finds a word among thousands without searching."""

import re
import sys
from pathlib import Path


class Table:
    def __init__(self):
        self.slots = [[] for _ in range(8)]  # in each slot a list of pairs [word, number]
        self.size = 0  # how many words it holds

    def slot(self, word):
        """The number of the slot this word belongs in, made out of its letters."""
        n = 0
        for letter in word:
            n = n * 31 + ord(letter)
        return n % len(self.slots)

    def get(self, word):
        """The number that was put in for this word, and 0 if there is none."""
        for w, number in self.slots[self.slot(word)]:
            if w == word:
                return number
        return 0

    def put(self, word, number):
        """Keeps this number for this word, in place of the one before."""
        for pair in self.slots[self.slot(word)]:
            if pair[0] == word:
                pair[1] = number
                return
        self.slots[self.slot(word)].append([word, number])
        self.size += 1
        if self.size > len(self.slots):
            self.grow()

    def grow(self):
        """Twice as many slots, and every word in the one where it belongs now."""
        pairs = [pair for slot in self.slots for pair in slot]
        self.slots = [[] for _ in range(2 * len(self.slots))]
        for pair in pairs:
            self.slots[self.slot(pair[0])].append(pair)


def looked_at(table, word):
    """How many words are compared until this one is found."""
    return 1 + [w for w, _ in table.slots[table.slot(word)]].index(word)


if __name__ == "__main__":
    here = Path(__file__).parent
    file = sys.argv[1] if len(sys.argv) > 1 else here / "book.txt"
    text = Path(file).read_text(encoding="utf-8").lower()
    words = re.findall(r"[a-z]+(?:'[a-z]+)*", text)
    counts = Table()
    for w in words:
        counts.put(w, counts.get(w) + 1)
    if not counts.size:
        sys.exit("The table is still empty.")
    print(f"{len(words)} words, {counts.size} of them different")
    fullest = max(map(len, counts.slots))
    print(f"{len(counts.slots)} slots, with at most {fullest} words in one")
    looks = sum(looked_at(counts, w) for w in words) / len(words)
    print(f"{looks:.1f} comparisons to find a word")
    row = {w: i + 1 for i, w in enumerate(dict.fromkeys(words))}  # its place in a list
    print(f"{sum(row[w] for w in words) / len(words):.1f} if they all stood in one list")
    for w in "alice", "rabbit", "dragon":
        print(f"{w}: {counts.get(w)}")
