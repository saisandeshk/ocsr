from collections import defaultdict
from typing import NamedTuple


def load(rows: list["Row"], source: dict[str, str], day: int) -> list["Row"]:
    """The rows after the state of the shop on this day has been added."""
    ...


def key_at(rows: list["Row"], id: str, day: int) -> int | None:
    """The key of the row of this customer that was valid on this day."""
    ...


def sales_by_city(
    rows: list["Row"], orders: list[tuple], then: bool
) -> dict[str, float]:
    """The sums by city: that of the day of the order, or that of today."""
    ...


# Ready to use:


class Row(NamedTuple):
    """A customer as they were from `since` until the day before `until`."""

    key: int
    id: str
    city: str
    since: int
    until: int | None = None
