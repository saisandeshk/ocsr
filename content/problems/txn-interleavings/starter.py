from collections.abc import Callable

Step = Callable[[dict, dict], bool | None]


def explore(shared: dict, programs: list[list[Step]]) -> tuple[dict, dict]:
    """All states in which everybody is done, and all in which nobody can go on,
    each with a schedule that leads there."""
    ...
