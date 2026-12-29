from typing import NamedTuple


def explain(ops: list["Op"], initial: object = None) -> list[int] | None:
    """An order in which a single copy could have done the operations, or None."""
    goal = (1 << len(ops)) - 1
    came_from = {(0, initial): None}
    stack = [(0, initial)]
    while stack:
        state = stack.pop()
        placed, value = state
        if placed == goal:
            return _way_to(state, came_from)
        still_open = [i for i in range(len(ops)) if not placed >> i & 1]
        first_end = min(ops[i].end for i in still_open)
        for i in still_open:
            op = ops[i]
            if op.start > first_end or op.kind == "read" and op.value != value:
                continue
            following = placed | 1 << i, op.value
            if following not in came_from:
                came_from[following] = state, i
                stack.append(following)
    return None


def _way_to(state, came_from):
    """The operations on the way from the beginning to this state."""
    order = []
    while came_from[state]:
        state, i = came_from[state]
        order.append(i)
    return order[::-1]


# Ready to use:


class Op(NamedTuple):
    """An operation of a client: when it was called and answered, and with what."""

    start: float
    end: float
    kind: str
    value: object
