import random


def classes(text: str) -> dict[tuple[int, ...], list[str]]:
    ends: dict[str, list[int]] = {}
    for start in range(len(text)):
        for end in range(start + 1, len(text) + 1):
            ends.setdefault(text[start:end], []).append(end)
    found: dict[tuple[int, ...], list[str]] = {}
    for word, places in ends.items():
        found.setdefault(tuple(places), []).append(word)
    return {places: sorted(words, key=len) for places, words in found.items()}


class Automaton:
    def __init__(self, text: str) -> None:
        self.next: list[dict[str, int]] = [{}]
        self.length = [0]
        self.link = [-1]
        self.ends = [0]
        last = 0
        for letter in text:
            last = self._extend(last, letter)
        for state in sorted(range(1, len(self.length)), key=lambda s: -self.length[s]):
            self.ends[self.link[state]] += self.ends[state]

    def _add(self, length: int, link: int, following: dict[str, int], ends: int) -> int:
        self.next.append(following)
        self.length.append(length)
        self.link.append(link)
        self.ends.append(ends)
        return len(self.length) - 1

    def _extend(self, last: int, letter: str) -> int:
        new = self._add(self.length[last] + 1, 0, {}, ends=1)
        p = last
        while p >= 0 and letter not in self.next[p]:
            self.next[p][letter] = new
            p = self.link[p]
        if p < 0:
            return new
        q = self.next[p][letter]
        if self.length[q] == self.length[p] + 1:
            self.link[new] = q
            return new
        copy = self._add(self.length[p] + 1, self.link[q], dict(self.next[q]), ends=0)
        while p >= 0 and self.next[p].get(letter) == q:
            self.next[p][letter] = copy
            p = self.link[p]
        self.link[q] = self.link[new] = copy
        return new

    def count(self, word: str) -> int:
        state = 0
        for letter in word:
            if letter not in self.next[state]:
                return 0
            state = self.next[state][letter]
        return self.ends[state]

    def distinct(self) -> int:
        links = self.link[1:]
        return sum(self.length) - sum(self.length[link] for link in links)

    def longest_common(self, other: str) -> str:
        state = length = 0
        best, end = 0, 0
        for i, letter in enumerate(other, 1):
            while state and letter not in self.next[state]:
                state = self.link[state]
                length = self.length[state]
            if letter in self.next[state]:
                state, length = self.next[state][letter], length + 1
            if length > best:
                best, end = length, i
        return other[end - best : end]
