from collections.abc import Callable
from functools import cache


def robustness(
    model: Callable[[str], str],
    examples: list[tuple[str, str]],
    changes: dict[str, Callable[[str], str]],
) -> tuple[float, float, dict[str, float | None]]:
    """The share that is right, the share that stays right with every change,
    and what each change breaks."""
    ...
