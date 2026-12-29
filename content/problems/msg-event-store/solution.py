from collections.abc import Callable, Iterable
from typing import NamedTuple


class Store:
    """Keeps what has happened, and never changes it."""

    def __init__(self):
        self.log: list[tuple[str, "Event"]] = []
        self.accounts: dict[str, list["Event"]] = {}

    def read(self, account: str) -> list["Event"]:
        """All events of an account."""
        return list(self.accounts.get(account, ()))

    def append(self, account: str, version: int, events: list["Event"]) -> int:
        """Appends events if the account has exactly `version` of them, or raises."""
        own = self.accounts.setdefault(account, [])
        if len(own) != version:
            raise Conflict(f"{account} has {len(own)} events and not {version}")
        own += events
        self.log += [(account, event) for event in events]
        return len(own)

    def everything(self, after: int) -> list[tuple[str, "Event"]]:
        """The events of all accounts without the first `after`."""
        return self.log[after:]


def balance(events: Iterable["Event"]) -> int:
    """What is on the account after these events."""
    return sum(e.amount if e.kind == "in" else -e.amount for e in events)


def withdraw(store: Store, account: str, amount: int) -> bool:
    """Takes money out if there is enough of it, and says whether it did."""
    while True:
        events = store.read(account)
        if balance(events) < amount:
            return False
        try:
            store.append(account, len(events), [Event("out", amount)])
            return True
        except Conflict:
            continue


class View:
    """A table that is computed from the events and can always be computed anew."""

    def __init__(self, store: Store, change: Callable[[dict, str, "Event"], None]):
        self.store = store
        self.change = change
        self.value: dict = {}
        self.position = 0

    def catch_up(self) -> int:
        """Processes all new events and returns how many there were."""
        new = self.store.everything(self.position)
        for account, event in new:
            self.change(self.value, account, event)
            self.position += 1
        return len(new)


# Ready to use:


class Event(NamedTuple):
    """Something that has happened to an account."""

    kind: str
    amount: int


class Conflict(Exception):
    """Somebody else has written in the meantime."""
