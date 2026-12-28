import sqlite3
from collections.abc import Callable


def once(
    db: sqlite3.Connection,
    key: str,
    request: dict,
    work: Callable[[sqlite3.Connection], object],
) -> object:
    """The answer of work(db), which is called at most once for each key.

    A repeated key gets the stored answer.
    A key that comes with another request is a ValueError.
    """
    ...


# Ready to use:


def new_db() -> sqlite3.Connection:
    """An empty database in memory, with a table for the answers
    and one for payments."""
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE answers "
        "(key TEXT PRIMARY KEY, request TEXT NOT NULL, answer TEXT NOT NULL)"
    )
    db.execute(
        "CREATE TABLE payments "
        "(id INTEGER PRIMARY KEY, name TEXT NOT NULL, cents INTEGER NOT NULL)"
    )
    return db
