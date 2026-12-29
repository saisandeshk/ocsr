import itertools


def run(table: str, limit: int) -> tuple[int, int] | None:
    """(steps, ones on the tape) of a machine that stops after at most `limit` steps,
    and None for one that does not. A table looks like "1RB1LB_1LA1RH"."""
    ...


def stopping_times(states: int, limit: int) -> list[int]:
    """For t = 0 … limit: how many of all machines with so many states stop after
    exactly t steps."""
    ...
