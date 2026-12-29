import random


def classes(text: str) -> dict[tuple[int, ...], list[str]]:
    """
    returns: for each set of places at which a substring ends, counted from 1 and
        sorted, the substrings that end exactly there, the shortest first
    """
    ...


class Automaton:
    """A graph whose walks from state 0 are exactly the substrings of a text."""

    def __init__(self, text: str) -> None:
        self.next: list[dict[str, int]] = [{}]
        self.length = [0]
        self.link = [-1]
        ...

    def count(self, word: str) -> int:
        """returns: how often the word occurs in the text"""
        ...

    def distinct(self) -> int:
        """returns: the number of different substrings, without the empty one"""
        ...

    def longest_common(self, other: str) -> str:
        """returns: the longest substring of both texts that ends first in other"""
        ...
