from collections.abc import Callable


def gate(
    rows: list[dict],
    truth: list,
    old: list,
    new: list,
    slices: dict[str, Callable[[dict], bool]],
    allowed: float,
) -> list[tuple[str, float, float]]:
    """Why the new model must not go out: where it is worse,
    with the accuracy of the old and of the new one."""
    ...
