from collections.abc import Callable


def solve(
    task: str,
    act: Callable[[str, list[str]], object],
    check: Callable[[object], str | None],
    reflect: Callable[[object, str], str],
    tries: int,
    remember: int,
) -> tuple[object | None, int, list[str]]:
    """The attempt that was right, or None, the number of tries,
    and the lessons at the end."""
    ...
