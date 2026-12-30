from typing import NamedTuple

Id = tuple[str, int]


class Letter(NamedTuple):
    char: str
    parent: Id | None
    side: str


Change = tuple[dict[Id, Letter], set[Id]]


def order(letters: dict[Id, Letter]) -> list[Id]:
    """returns: the names of the letters, in the order in which they are read"""
    ...


class Copy:
    """One person's copy of a text that several people write at the same time."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.count = 0
        self.letters: dict[Id, Letter] = {}
        self.gone: set[Id] = set()

    def text(self) -> str:
        """returns: the text as this person sees it"""
        ...

    def insert(self, place: int, text: str) -> Change:
        """Writes text so that place letters stand before it.

        returns: the new letters, and an empty set
        """
        ...

    def delete(self, place: int, count: int) -> Change:
        """Removes count letters, after the first place ones.

        returns: an empty dictionary, and the names of the removed letters
        """
        ...

    def merge(self, letters: dict[Id, Letter], gone: set[Id]) -> None:
        """Takes over a change of somebody else, or all that another copy has."""
        ...
