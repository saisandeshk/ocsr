from collections.abc import Callable

Step = tuple[str, Callable[[], object], Callable[[], object]]


def run_saga(steps: list[Step], log: list[tuple[str, str]]) -> bool:
    """Does all steps, or takes back those that were done.
    Goes on where the log ends.

    steps: (name, do, undo) for each. log: what has happened, and grows here.
    Returns whether all steps are done.
    """
    done = {name for what, name in log if what == "done"}
    undone = {name for what, name in log if what == "undone"}
    refused = any(what == "refused" for what, _ in log)
    for name, do, _ in steps:
        if refused:
            break
        if name in done:
            continue
        try:
            do()
        except Refused:
            log.append(("refused", name))
            refused = True
        else:
            log.append(("done", name))
            done.add(name)
    if not refused:
        return True
    for name, _, undo in reversed(steps):
        if name in done and name not in undone:
            undo()
            log.append(("undone", name))
    return False


# Ready to use:


class Refused(Exception):
    """A step says no, for good: the hotel is full."""
