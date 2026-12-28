import heapq
import itertools
from collections.abc import Callable

Action = tuple[str, set[str], set[str], set[str], float]


def plan(facts: set[str], goal: set[str], actions: list[Action]) -> list[str] | None:
    """The names of the actions that reach the goal at the least cost, or None."""
    number = itertools.count()
    heap = [(0.0, next(number), frozenset(facts), [])]
    done: set[frozenset[str]] = set()
    while heap:
        cost, _, now, names = heapq.heappop(heap)
        if goal <= now:
            return names
        if now in done:
            continue
        done.add(now)
        for name, needs, adds, removes, price in actions:
            if needs <= now:
                heapq.heappush(
                    heap,
                    (
                        cost + price,
                        next(number),
                        (now - removes) | adds,
                        [*names, name],
                    ),
                )
    return None


def reach(
    facts: set[str],
    goal: set[str],
    actions: list[Action],
    attempt: Callable[[str], bool],
) -> tuple[bool, list[str]]:
    """Whether the goal was reached in the real world,
    and everything that was attempted."""
    facts, actions = set(facts), list(actions)
    attempted: list[str] = []
    while (names := plan(facts, goal, actions)) is not None:
        for name in names:
            action = next(a for a in actions if a[0] == name)
            attempted.append(name)
            if not attempt(name):
                actions.remove(action)
                break
            facts = (facts - action[3]) | action[2]
        else:
            return True, attempted
    return False, attempted
