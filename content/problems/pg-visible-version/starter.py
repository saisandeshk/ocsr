from typing import NamedTuple


def take(running: set[int], high: int) -> "Snapshot":
    """What a reader notes at the start: who is running, and the next free number."""
    ...


def is_visible(
    version: "Version", snapshot: "Snapshot", committed: set[int], me: int | None = None
) -> bool:
    """Whether the reader with this snapshot sees the version."""
    ...


def read(
    versions: list["Version"],
    snapshot: "Snapshot",
    committed: set[int],
    me: int | None = None,
) -> object:
    """The value of the version that the reader sees, or None."""
    ...


# Ready to use:


class Version(NamedTuple):
    """A version of a row, with the transactions that created and ended it."""

    value: object
    xmin: int
    xmax: int | None = None


class Snapshot(NamedTuple):
    """Everything below `low` had ended, and nothing from `high` on had."""

    low: int
    high: int
    running: frozenset[int]
