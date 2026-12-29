import math
from collections.abc import Collection, Sequence
from itertools import combinations

Times = dict[str, dict[str, float]]


def commit_time(
    rtt: Times, leader: str, copies: Collection[str], lost: Collection[str] = ()
) -> float:
    """How long the leader waits until a majority of the copies has the write."""
    answers = [math.inf if c in lost else rtt[leader][c] for c in copies if c != leader]
    return sorted([0, *answers])[len(copies) // 2]


def write_time(
    rtt: Times,
    users: dict[str, float],
    leader: str,
    copies: Collection[str],
    lost: Collection[str] = (),
) -> float:
    """The mean time of a write, weighted by where the writes come from."""
    way = sum(n * rtt[region][leader] for region, n in users.items())
    return way / sum(users.values()) + commit_time(rtt, leader, copies, lost)


def best(
    rtt: Times,
    users: dict[str, float],
    copies: Sequence[str],
    lost: Collection[str] = (),
) -> tuple[str, float] | None:
    """The best leader and its mean time, or None if there is no majority."""
    times = {
        c: write_time(rtt, users, c, copies, lost) for c in copies if c not in lost
    }
    leader = min(times, key=times.get, default=None)
    if leader is None or times[leader] == math.inf:
        return None
    return leader, times[leader]
