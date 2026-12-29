from collections.abc import Callable, Hashable, Iterable, Iterator

State = Hashable
Step = tuple[int, State]
Graph = dict[State, list[Step]]


def graph(start: State, moves: Callable[[State], Iterable[Step]]) -> Graph:
    """returns: for each state that can be reached, the list of its steps"""
    ...


def trap(steps: Graph, states: set[State], fairness: str) -> set[State] | None:
    """fairness: "none", "weak" or "strong"
    returns: some of the states, among which a fair run can go around forever,
    or None"""
    ...


def starves(
    start: State,
    moves: Callable[[State], Iterable[Step]],
    waits: Callable[[State], bool],
    fairness: str,
) -> tuple[list[Step], list[Step]] | None:
    """returns: the way into a loop and the loop, for a fair run that waits forever,
    or None if there is no such run"""
    ...


# Ready to use:


def components(steps: Graph, states: set[State]) -> Iterator[set[State]]:
    """yields: the strongly connected parts of the graph that these states form"""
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
    """
    Two threads that want a lock again and again. A state is (place, place, turn),
    and a place is "out", "waits" or "in". Whoever begins to wait gives the turn to
    the other one.
    may_enter(other, mine): where the other one is, and whether the turn is mine
    spins: whether a thread that may not enter does steps that change nothing
    returns: the function moves of this system, which begins in ("out", "out", 0)
    """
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
