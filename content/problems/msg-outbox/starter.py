import copy
from collections.abc import Callable
from contextlib import contextmanager


def place(shop: "Database", number: int, item: str, count: int) -> None:
    """Saves an order together with the message about it."""
    ...


def relay(shop: "Database", send: Callable[[int, tuple[str, int]], None]) -> None:
    """Sends all messages of the outbox, each at least once."""
    ...


def receive(warehouse: "Database", number: int, message: tuple[str, int]) -> None:
    """Takes the goods out of the stock, once for each number."""
    ...


# Ready to use:


class Crash(Exception):
    """The program is dead."""


class Database:
    """Dictionaries with names, and transactions that hold as a whole or not at all."""

    def __init__(self, **tables: dict):
        self._tables = tables

    @contextmanager
    def transaction(self):
        """A copy of all tables. The changes become valid at the end of the block."""
        tables = copy.deepcopy(self._tables)
        yield tables
        self._tables = tables

    def look(self, name: str) -> dict:
        """A copy of one table as it is now."""
        return copy.deepcopy(self._tables[name])
