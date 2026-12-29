from math import inf

Instruction = tuple[str, str, tuple[str, ...]]
Times = tuple[int, int, int, int]


def producers(program: list[Instruction]) -> list[tuple[int | None, ...]]:
    last: dict[str, int] = {}
    found = []
    for i, (_, target, reads) in enumerate(program):
        found.append(tuple(last.get(register) for register in reads))
        last[target] = i
    return found


def limit(program: list[Instruction], latency: dict[str, int]) -> int:
    done: list[int] = []
    for (kind, *_), needs in zip(program, producers(program)):
        ready = max((done[p] for p in needs if p is not None), default=0)
        done.append(ready + latency[kind])
    return max(done, default=0)


def simulate(
    program: list[Instruction], latency: dict[str, int], window: int, width: int
) -> list[Times]:
    n = len(program)
    needs = [{p for p in found if p is not None} for found in producers(program)]
    enter, start, leave = [0] * n, [0] * n, [0] * n
    done: list[float] = [inf] * n
    waiting: list[int] = []
    oldest = entered = cycle = 0
    while oldest < n:
        cycle += 1
        for _ in range(width):
            if oldest < entered and done[oldest] < cycle:
                leave[oldest] = cycle
                oldest += 1
        ready = [i for i in waiting if all(done[p] < cycle for p in needs[i])]
        for i in ready[:width]:
            start[i], done[i] = cycle, cycle + latency[program[i][0]] - 1
            waiting.remove(i)
        for _ in range(width):
            if entered < n and entered - oldest < window:
                enter[entered] = cycle
                waiting.append(entered)
                entered += 1
    return list(zip(enter, start, done, leave))
