def _waiting_for(
    subtasks: list[str], dependencies: list[tuple[str, str]]
) -> dict[str, set[str]]:
    """For each subtask, in the order of the list,
    the subtasks that have to come before it."""
    waiting = {name: set() for name in subtasks}
    for before, after in dependencies:
        if before not in waiting or after not in waiting:
            raise ValueError(f"the plan has no such subtask: {before} -> {after}")
        waiting[after].add(before)
    return waiting


def order_subtasks(
    subtasks: list[str], dependencies: list[tuple[str, str]]
) -> list[str]:
    """An order for one worker. dependencies are pairs (before, after)."""
    waiting, order = _waiting_for(subtasks, dependencies), []
    while waiting:
        ready = next((name for name, before in waiting.items() if not before), None)
        if ready is None:
            raise ValueError(f"these subtasks wait for each other: {list(waiting)}")
        order.append(ready)
        del waiting[ready]
        for before in waiting.values():
            before.discard(ready)
    return order


def parallel_waves(
    subtasks: list[str], dependencies: list[tuple[str, str]]
) -> list[list[str]]:
    """Waves for many workers: all subtasks of a wave can run at the same time."""
    waiting, waves = _waiting_for(subtasks, dependencies), []
    while waiting:
        ready = [name for name, before in waiting.items() if not before]
        if not ready:
            raise ValueError(f"these subtasks wait for each other: {list(waiting)}")
        waves.append(ready)
        waiting = {
            name: before.difference(ready) for name, before in waiting.items() if before
        }
    return waves
