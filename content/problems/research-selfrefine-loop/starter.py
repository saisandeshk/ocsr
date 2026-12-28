from collections.abc import Callable


def refine(
    task: str,
    write: Callable[[str, str | None, str | None], str],
    judge: Callable[[str, str], tuple[float, str | None]],
    rounds: int,
    patience: int,
) -> tuple[str, float, int]:
    """The best draft, its score, and how many drafts were written."""
    ...
