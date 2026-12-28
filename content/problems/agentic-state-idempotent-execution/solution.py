import json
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
    asked = json.dumps(request, sort_keys=True)
    with db:
        seen = db.execute(
            "SELECT request, answer FROM answers WHERE key = ?", (key,)
        ).fetchone()
        if seen:
            if seen[0] != asked:
                raise ValueError(f"the key {key} was used for another request")
            return json.loads(seen[1])
        answer = work(db)
        db.execute(
            "INSERT INTO answers VALUES (?, ?, ?)", (key, asked, json.dumps(answer))
        )
    return answer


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
