import copy
from collections.abc import Callable
from contextlib import contextmanager


def place(shop: "Database", number: int, item: str, count: int) -> None:
    """Saves an order together with the message about it."""
    with shop.transaction() as tables:
        if number not in tables["orders"]:
            tables["orders"][number] = tables["outbox"][number] = item, count


def relay(shop: "Database", send: Callable[[int, tuple[str, int]], None]) -> None:
    """Sends all messages of the outbox, each at least once."""
    for number, message in shop.look("outbox").items():
        send(number, message)
        with shop.transaction() as tables:
            del tables["outbox"][number]


def receive(warehouse: "Database", number: int, message: tuple[str, int]) -> None:
    """Takes the goods out of the stock, once for each number."""
    item, count = message
    with warehouse.transaction() as tables:
        if number not in tables["seen"]:
            tables["seen"][number] = True
            tables["stock"][item] -= count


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
