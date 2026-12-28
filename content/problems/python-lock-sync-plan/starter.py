Step = tuple[str, str | None, str | None]


def plan(should: dict[str, str], now: dict[str, str]) -> list[Step]:
    """The steps (package, old, new), sorted by package, that turn now into should.

    None: not installed.
    """
    ...


def apply(steps: list[Step], now: dict[str, str]) -> dict[str, str]:
    """The state after these steps, as a new dictionary.

    ValueError if a step expects another old version.
    """
    ...
