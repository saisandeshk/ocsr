def order_subtasks(
    subtasks: list[str], dependencies: list[tuple[str, str]]
) -> list[str]:
    """An order for one worker. dependencies are pairs (before, after)."""
    ...


def parallel_waves(
    subtasks: list[str], dependencies: list[tuple[str, str]]
) -> list[list[str]]:
    """Waves for many workers: all subtasks of a wave can run at the same time."""
    ...
