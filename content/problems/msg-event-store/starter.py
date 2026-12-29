from collections.abc import Callable, Iterable
from typing import NamedTuple


class Store:
    """Keeps what has happened, and never changes it."""

    def __init__(self):
        ...

    def read(self, account: str) -> list["Event"]:
        """All events of an account."""
        ...

    def append(self, account: str, version: int, events: list["Event"]) -> int:
        """Appends events if the account has exactly `version` of them, or raises."""
        ...

    def everything(self, after: int) -> list[tuple[str, "Event"]]:
        """The events of all accounts without the first `after`."""
        ...


def balance(events: Iterable["Event"]) -> int:
    """What is on the account after these events."""
    ...


def withdraw(store: Store, account: str, amount: int) -> bool:
    """Takes money out if there is enough of it, and says whether it did."""
    ...


class View:
    """A table that is computed from the events and can always be computed anew."""

    def __init__(self, store: Store, change: Callable[[dict, str, "Event"], None]):
        ...

    def catch_up(self) -> int:
        """Processes all new events and returns how many there were."""
        ...


# Ready to use:


class Event(NamedTuple):
    """Something that has happened to an account."""

    kind: str
    amount: int


class Conflict(Exception):
    """Somebody else has written in the meantime."""
