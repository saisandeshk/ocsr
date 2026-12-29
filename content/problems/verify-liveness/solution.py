from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator

State = Hashable
Step = tuple[int, State]
Graph = dict[State, list[Step]]


def graph(start: State, moves: Callable[[State], Iterable[Step]]) -> Graph:
    found, work = {}, [start]
    while work:
        state = work.pop()
        if state not in found:
            found[state] = list(moves(state))
            work += [after for _, after in found[state]]
    return found


def able(steps: Graph, state: State) -> set[int]:
    """returns: the threads that can do something in a state"""
    return {thread for thread, _ in steps[state]}


def trap(steps: Graph, states: set[State], fairness: str) -> set[State] | None:
    for part in components(steps, states):
        active = {t for s in part for t, after in steps[s] if after in part}
        if not active:
            if not any(steps[s] for s in part):
                return part
            continue
        can = [able(steps, s) for s in part]
        if fairness == "weak" and set.intersection(*can) - active:
            continue
        passed_over = set.union(*can) - active
        if fairness == "strong" and passed_over:
            rest = {s for s in part if not able(steps, s) & passed_over}
            part = trap(steps, rest, fairness)
        if part:
            return part
    return None


def starves(
    start: State,
    moves: Callable[[State], Iterable[Step]],
    waits: Callable[[State], bool],
    fairness: str,
) -> tuple[list[Step], list[Step]] | None:
    steps = graph(start, moves)
    states = trap(steps, {s for s in steps if waits(s)}, fairness)
    if states is None:
        return None
    way = []
    if start not in states:
        way = walk(steps, start, steps, lambda _, __, after: after in states)
    here = home = way[-1][1] if way else start
    if not steps[home]:
        return way, []
    loop = []
    threads = set().union(*(able(steps, s) for s in states))
    for t in sorted(threads) if fairness != "none" else ():

        def fair_to_t(state, thread, _):
            pauses = fairness == "weak" and t not in able(steps, state)
            return thread == t or pauses

        loop += walk(steps, here, states, fair_to_t)
        here = loop[-1][1]
    if here != home or not loop:
        loop += walk(steps, here, states, lambda _, __, after: after == home)
    return way, loop


def walk(
    steps: Graph,
    begin: State,
    inside: Iterable[State],
    good: Callable[[State, int, State], bool],
) -> list[Step]:
    """returns: the shortest way within some states, up to a step that is good"""
    seen, work = {begin}, deque([(begin, [])])
    while work:
        state, way = work.popleft()
        for thread, after in steps[state]:
            if after in inside:
                if good(state, thread, after):
                    return [*way, (thread, after)]
                if after not in seen:
                    seen.add(after)
                    work.append((after, [*way, (thread, after)]))
    raise ValueError("there is no such way")


def components(steps: Graph, states: set[State]) -> Iterator[set[State]]:
    number, low, above = {}, {}, []
    for root in states:
        if root in number:
            continue
        work = [(root, None)]
        while work:
            state, onward = work.pop()
            if onward is None:
                number[state] = low[state] = len(number)
                above.append(state)
                onward = iter([a for _, a in steps[state] if a in states])
            for after in onward:
                if after not in number:
                    work += [(state, onward), (after, None)]
                    break
                low[state] = min(low[state], low.get(after, number[after]))
            else:
                if low[state] == number[state]:
                    part = set()
                    while state not in part:
                        part.add(above.pop())
                    low |= dict.fromkeys(part, len(steps))
                    yield part
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[state])


def lock(may_enter: Callable[[str, bool], bool], spins: bool) -> Callable:
    after = {"out": "waits", "waits": "in", "in": "out"}

    def moves(state):
        for t in (0, 1):
            me, other, turn = state[t], state[1 - t], state[2]
            if me != "waits" or may_enter(other, turn == t):
                places = [other, other, turn]
                places[t] = after[me]
                if me == "out":
                    places[2] = 1 - t
                yield t, tuple(places)
            elif spins:
                yield t, state

    return moves
