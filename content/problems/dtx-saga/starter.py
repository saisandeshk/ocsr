from collections.abc import Callable


Step = tuple[str, Callable[[], object], Callable[[], object]]


def run_saga(steps: list[Step], log: list[tuple[str, str]]) -> bool:
    """Does all steps, or takes back those that were done.
    Goes on where the log ends.

    steps: (name, do, undo) for each. log: what has happened, and grows here.
    Returns whether all steps are done.
    """
    ...


# Ready to use:


class Refused(Exception):
    """A step says no, for good: the hotel is full."""
