from collections.abc import Container
from fractions import Fraction


def schedule(
    tasks: dict[str, tuple[int, Container[int]]], ticks: int, lift: bool = True
) -> list[str | None]:
    """Who gets the processor at each tick, or None if nobody wants it.

    tasks: name -> (weight, the ticks at which it wants to run).
    lift: whether a task that wakes up is brought up to the others.
    """
    used = dict.fromkeys(tasks, Fraction(0))
    floor = Fraction(0)
    before: list[str] = []
    plan: list[str | None] = []
    for tick in range(ticks):
        awake = [name for name, (_, wants) in tasks.items() if tick in wants]
        for name in awake:
            if lift and name not in before:
                used[name] = max(used[name], floor)
        chosen = min(awake, key=used.get, default=None)
        if chosen is not None:
            used[chosen] += Fraction(1, tasks[chosen][0])
            floor = max(floor, min(used[name] for name in awake))
        plan.append(chosen)
        before = awake
    return plan


def longest_wait(plan: list[str | None], name: str, wants: Container[int]) -> int:
    """For how many ticks in a row a task wanted to run and did not, at most."""
    longest = wait = 0
    for tick, runs in enumerate(plan):
        wait = wait + 1 if tick in wants and runs != name else 0
        longest = max(longest, wait)
    return longest
