import itertools


def run(table: str, limit: int) -> tuple[int, int] | None:
    """(steps, ones on the tape) of a machine that stops after at most `limit` steps,
    and None for one that does not. A table looks like "1RB1LB_1LA1RH"."""
    rows = dict(zip("ABCDEFG", table.split("_")))
    ones, at, state = set(), 0, "A"
    for steps in range(1, limit + 1):
        place = 3 * (at in ones)
        write, move, state = rows[state][place : place + 3]
        if write == "1":
            ones.add(at)
        else:
            ones.discard(at)
        at += 1 if move == "R" else -1
        if state == "H":
            return steps, len(ones)
    return None


def stopping_times(states: int, limit: int) -> list[int]:
    """For t = 0 … limit: how many of all machines with so many states stop after
    exactly t steps."""
    letters = "ABCDEFG"[:states] + "H"
    entries = ["".join(e) for e in itertools.product("01", "LR", letters)]
    rows = ["".join(pair) for pair in itertools.product(entries, repeat=2)]
    count = [0] * (limit + 1)
    for table in itertools.product(rows, repeat=states):
        if done := run("_".join(table), limit):
            count[done[0]] += 1
    return count
