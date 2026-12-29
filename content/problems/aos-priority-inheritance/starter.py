from dataclasses import dataclass


def simulate(tasks: list["Task"], inherit: bool) -> tuple[str, list[int]]:
    """Lets the most important task run at each tick that can.

    Returns the number of the task that ran at each tick, as a text with "-" for nobody,
    and for each task the tick at whose end it was finished.
    """
    ...


# Ready to use:


@dataclass(frozen=True)
class Task:
    """When it comes, how important it is, and what it does: "." is a tick of work,
    "A" takes the lock A, "a" gives it back."""

    start: int
    priority: int
    steps: str
