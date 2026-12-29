from dataclasses import dataclass


def simulate(tasks: list["Task"], inherit: bool) -> tuple[str, list[int]]:
    """Lets the most important task run at each tick that can.

    Returns the number of the task that ran at each tick, as a text with "-" for nobody,
    and for each task the tick at whose end it was finished.
    """
    at = [0] * len(tasks)  # the next step of each task
    owner: dict[str, int] = {}
    finished = [0] * len(tasks)
    line = ""

    def blocker(i: int) -> int | None:
        """Who has the lock that a task needs for its next step."""
        return owner.get(tasks[i].steps[at[i]])

    while not all(finished):
        ready = [
            i for i, t in enumerate(tasks) if t.start <= len(line) and not finished[i]
        ]
        rank = {i: tasks[i].priority for i in ready}
        if inherit:
            for i in ready:
                holder = blocker(i)
                while holder is not None:
                    rank[holder] = max(rank[holder], tasks[i].priority)
                    holder = blocker(holder)
        free = [i for i in ready if blocker(i) is None]
        if not free:
            line += "-"
            continue
        i = max(free, key=rank.get)
        steps = tasks[i].steps
        if steps[at[i]].isupper():
            owner[steps[at[i]]] = i
            at[i] += 1
            continue
        line += str(i)
        at[i] += 1
        while at[i] < len(steps) and steps[at[i]].islower():
            del owner[steps[at[i]].upper()]
            at[i] += 1
        if at[i] == len(steps):
            finished[i] = len(line)
    return line, finished


# Ready to use:


@dataclass(frozen=True)
class Task:
    """When it comes, how important it is, and what it does: "." is a tick of work,
    "A" takes the lock A, "a" gives it back."""

    start: int
    priority: int
    steps: str
