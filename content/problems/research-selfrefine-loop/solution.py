from collections.abc import Callable


def refine(
    task: str,
    write: Callable[[str, str | None, str | None], str],
    judge: Callable[[str, str], tuple[float, str | None]],
    rounds: int,
    patience: int,
) -> tuple[str, float, int]:
    """The best draft, its score, and how many drafts were written."""
    draft = criticism = None
    best, best_score, since = "", float("-inf"), 0
    for n in range(1, rounds + 1):
        draft = write(task, draft, criticism)
        score, criticism = judge(task, draft)
        since += 1
        if score > best_score:
            best, best_score, since = draft, score, 0
        if criticism is None or since == patience:
            break
    return best, best_score, n
