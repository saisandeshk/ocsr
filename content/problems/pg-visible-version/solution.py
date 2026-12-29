from typing import NamedTuple


def take(running: set[int], high: int) -> "Snapshot":
    """What a reader notes at the start: who is running, and the next free number."""
    return Snapshot(min(running, default=high), high, frozenset(running))


def is_visible(
    version: "Version", snapshot: "Snapshot", committed: set[int], me: int | None = None
) -> bool:
    """Whether the reader with this snapshot sees the version."""

    def counts(tx: int) -> bool:
        if tx == me:
            return True
        ended = tx < snapshot.low or (tx < snapshot.high and tx not in snapshot.running)
        return ended and tx in committed

    return counts(version.xmin) and (version.xmax is None or not counts(version.xmax))


def read(
    versions: list["Version"],
    snapshot: "Snapshot",
    committed: set[int],
    me: int | None = None,
) -> object:
    """The value of the version that the reader sees, or None."""
    for version in versions:
        if is_visible(version, snapshot, committed, me):
            return version.value
    return None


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
