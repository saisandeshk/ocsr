from collections.abc import Callable
from typing import NamedTuple

from _load import load_solution

is_visible = load_solution("pg-visible-version").is_visible


def horizon(snapshots: list["Snapshot"], next_id: int) -> int:
    """The number below which every open snapshot knows how everything ended."""
    ...


def keep_by_horizon(
    versions: list["Version"],
    snapshots: list["Snapshot"],
    running: set[int],
    committed: set[int],
    next_id: int,
) -> list["Version"]:
    """The versions that stay if only the oldest snapshot is asked."""
    ...


def keep_exact(
    versions: list["Version"],
    snapshots: list["Snapshot"],
    running: set[int],
    committed: set[int],
) -> list["Version"]:
    """The versions that somebody can still need."""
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
