import math
from collections.abc import Collection, Sequence
from itertools import combinations

Times = dict[str, dict[str, float]]


def commit_time(
    rtt: Times, leader: str, copies: Collection[str], lost: Collection[str] = ()
) -> float:
    """How long the leader waits until a majority of the copies has the write."""
    ...


def write_time(
    rtt: Times,
    users: dict[str, float],
    leader: str,
    copies: Collection[str],
    lost: Collection[str] = (),
) -> float:
    """The mean time of a write, weighted by where the writes come from."""
    ...


def best(
    rtt: Times,
    users: dict[str, float],
    copies: Sequence[str],
    lost: Collection[str] = (),
) -> tuple[str, float] | None:
    """The best leader and its mean time, or None if there is no majority."""
    ...
