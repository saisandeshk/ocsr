from collections.abc import Callable
from typing import NamedTuple

from _load import load_solution

is_visible = load_solution("pg-visible-version").is_visible


def horizon(snapshots: list["Snapshot"], next_id: int) -> int:
    """The number below which every open snapshot knows how everything ended."""
    return min((s.low for s in snapshots), default=next_id)


def keep_by_horizon(
    versions: list["Version"],
    snapshots: list["Snapshot"],
    running: set[int],
    committed: set[int],
    next_id: int,
) -> list["Version"]:
    """The versions that stay if only the oldest snapshot is asked."""
    limit = horizon(snapshots, next_id)
    return _keep(versions, running, committed, lambda v: v.xmax >= limit)


def keep_exact(
    versions: list["Version"],
    snapshots: list["Snapshot"],
    running: set[int],
    committed: set[int],
) -> list["Version"]:
    """The versions that somebody can still need."""
    return _keep(
        versions,
        running,
        committed,
        lambda v: any(is_visible(v, s, committed) for s in snapshots),
    )


def _keep(versions, running, committed, is_needed: Callable):
    """Leaves out what was rolled back, and what has ended and is not needed."""
    return [
        v
        for v in versions
        if v.xmin in running
        or (v.xmin in committed and (v.xmax not in committed or is_needed(v)))
    ]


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
