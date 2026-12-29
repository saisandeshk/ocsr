Settings = dict[str, list]
Pair = frozenset[tuple[str, object]]


def missing(settings: Settings, runs: list[dict]) -> set[Pair]:
    """All pairs of values of two different settings that occur together in no run."""
    ...


def plan(settings: Settings) -> list[dict]:
    """A few runs, each with a value for every setting, in which all pairs occur."""
    ...
