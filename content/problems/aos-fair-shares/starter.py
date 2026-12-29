from collections.abc import Container


def schedule(
    tasks: dict[str, tuple[int, Container[int]]], ticks: int, lift: bool = True
) -> list[str | None]:
    """Who gets the processor at each tick, or None if nobody wants it.

    tasks: name -> (weight, the ticks at which it wants to run).
    lift: whether a task that wakes up is brought up to the others.
    """
    ...


def longest_wait(plan: list[str | None], name: str, wants: Container[int]) -> int:
    """For how many ticks in a row a task wanted to run and did not, at most."""
    ...
