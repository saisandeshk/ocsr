from collections import defaultdict
from typing import NamedTuple


def load(rows: list["Row"], source: dict[str, str], day: int) -> list["Row"]:
    """The rows after the state of the shop on this day has been added."""
    rows = [
        row._replace(until=day)
        if row.until is None and source.get(row.id) != row.city
        else row
        for row in rows
    ]
    known = {row.id for row in rows if row.until is None}
    key = max((row.key for row in rows), default=0)
    for id, city in source.items():
        if id not in known:
            key += 1
            rows.append(Row(key, id, city, day))
    return rows


def key_at(rows: list["Row"], id: str, day: int) -> int | None:
    """The key of the row of this customer that was valid on this day."""
    for row in rows:
        if row.id == id and row.since <= day and (row.until is None or day < row.until):
            return row.key
    return None


def sales_by_city(
    rows: list["Row"], orders: list[tuple], then: bool
) -> dict[str, float]:
    """The sums by city: that of the day of the order, or that of today."""
    city = {row.key: row.city for row in rows}
    last = {row.id: row.key for row in rows}
    sums: dict[str, float] = defaultdict(int)
    for id, day, amount in orders:
        sums[city[key_at(rows, id, day) if then else last[id]]] += amount
    return dict(sums)


# Ready to use:


class Row(NamedTuple):
    """A customer as they were from `since` until the day before `until`."""

    key: int
    id: str
    city: str
    since: int
    until: int | None = None
