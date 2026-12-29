Statement = tuple[str, str, str]


def points_to(program: list[Statement]) -> dict[str, set[str]]:
    """For each variable of the program, the variables whose address it may hold."""
    ...


def may_change(program: list[Statement], x: str) -> list[int]:
    """The numbers of the statements that may give the variable x a new value,
    in rising order."""
    ...
