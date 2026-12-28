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
    lessons: list[str] = []
    for n in range(1, tries + 1):
        attempt = act(task, list(lessons))
        error = check(attempt)
        if error is None:
            return attempt, n, lessons
        lesson = reflect(attempt, error)
        lessons = [x for x in lessons if x != lesson] + [lesson]
        lessons = lessons[-remember:]
    return None, tries, lessons
