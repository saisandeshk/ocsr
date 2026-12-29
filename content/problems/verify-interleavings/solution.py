from collections import deque
from collections.abc import Callable, Iterator

Memory = dict[str, int]
Step = Callable[[Memory], Memory | None]
Places = tuple[int, ...]


def reachable(
    threads: list[list[Step]], memory: Memory
) -> Iterator[tuple[Places, Memory, tuple[int, ...]]]:
    """Every situation that some order of the steps leads to, once each: how far each
    thread is, the memory, and the shortest way there. The shortest ways come first."""
    queue = deque([((0,) * len(threads), memory, ())])
    seen = {(queue[0][0], frozenset(memory.items()))}
    while queue:
        places, memory, way = queue.popleft()
        yield places, memory, way
        for t, after in moves(threads, places, memory):
            there = tuple(p + (i == t) for i, p in enumerate(places))
            key = there, frozenset(after.items())
            if key not in seen:
                seen.add(key)
                queue.append((there, after, (*way, t)))


def find(
    threads: list[list[Step]],
    memory: Memory,
    bad: Callable[[Places, Memory], bool],
) -> tuple[str, tuple[int, ...]] | None:
    """The shortest way to a situation that is "bad" or "stuck", or None."""
    end = tuple(map(len, threads))
    for places, now, way in reachable(threads, memory):
        if bad(places, now):
            return "bad", way
        if places != end and not moves(threads, places, now):
            return "stuck", way
    return None


def moves(
    threads: list[list[Step]], places: Places, memory: Memory
) -> list[tuple[int, Memory]]:
    """The threads that can do their next step, each with the memory after it."""
    left = [(t, threads[t][p]) for t, p in enumerate(places) if p < len(threads[t])]
    done = [(t, step(memory)) for t, step in left]
    return [(t, after) for t, after in done if after is not None]
