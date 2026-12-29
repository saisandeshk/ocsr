from collections import defaultdict
from collections.abc import Hashable, Iterator
from typing import Any

Trace = list[tuple[Hashable, str, Any]]


def edges(trace: Trace) -> dict[tuple[Any, Any], set[tuple[Hashable, frozenset]]]:
    holds: dict[Hashable, set] = defaultdict(set)
    seen: dict[tuple[Any, Any], set[tuple[Hashable, frozenset]]] = {}
    for thread, action, lock in trace:
        if action == "unlock":
            holds[thread].remove(lock)
            continue
        for held in holds[thread]:
            who = (thread, frozenset(holds[thread]))
            seen.setdefault((held, lock), set()).add(who)
        holds[thread].add(lock)
    return seen


def deadlocks(trace: Trace) -> list[tuple]:
    seen = edges(trace)
    after = defaultdict(list)
    for (a, b), who in seen.items():
        after[a].append((b, who))

    def circles(path: tuple, threads: frozenset, taken: frozenset) -> Iterator[tuple]:
        for lock, who in after[path[-1]]:
            if lock < path[0] or lock in path[1:]:
                continue
            for thread, held in who:
                if thread in threads or held & taken:
                    continue
                if lock == path[0]:
                    yield path
                else:
                    yield from circles((*path, lock), threads | {thread}, taken | held)

    none: frozenset = frozenset()
    return sorted({c for lock in list(after) for c in circles((lock,), none, none)})
