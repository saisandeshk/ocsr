from typing import NamedTuple

Grammar = dict[str, list[tuple[str, ...]]]
END = "$"


class WrongWord(Exception):
    """args: the place of the word, and all words that would have been right there"""


class State(NamedTuple):
    actions: dict[str, set[tuple]]
    goto: dict[str, int]


def first(grammar: Grammar) -> dict[str, set[str]]:
    """returns: for each name, the words that its texts can begin with,
    and "" if its text can be empty"""
    ...


def build(grammar: Grammar, start: str) -> list[State]:
    """returns: the states of the parser. State 0 is the one it begins in"""
    ...


def parse(table: list[State], words: list[str]) -> tuple:
    """returns: the tree (name, child, child, ...) of the text"""
    ...


def conflict(table: list[State]) -> tuple[list[str], str] | None:
    """returns: the shortest way to a state with a choice, and the word for which
    it has several actions, or None"""
    ...
