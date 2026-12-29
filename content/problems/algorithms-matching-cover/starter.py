def largest_matching(near: list[list[int]]) -> list[int | None]:
    """For each person their task, or None. As many as possible have one.

    near[i]: the tasks that person i can do.
    """
    ...


def smallest_cover(
    near: list[list[int]], partner: list[int | None]
) -> tuple[set[int], set[int]]:
    """(people, tasks): every possible pair has one of them, and there are as many
    of them as there are pairs in this largest matching."""
    ...
