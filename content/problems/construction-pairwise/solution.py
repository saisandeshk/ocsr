from itertools import combinations, product

Settings = dict[str, list]
Pair = frozenset[tuple[str, object]]


def missing(settings: Settings, runs: list[dict]) -> set[Pair]:
    """All pairs of values of two different settings that occur together in no run."""
    return set(pairs(settings)).difference(*map(inside, runs))


def plan(settings: Settings) -> list[dict]:
    """A few runs, each with a value for every setting, in which all pairs occur."""
    runs, left = [], missing(settings, [])
    for pair in pairs(settings):
        if pair not in left:
            continue
        run = dict(pair)

        def gain(name: str, value) -> tuple[int, int]:
            """How many missing pairs this value makes with those chosen already,
            and in how many it occurs at all."""
            now = sum({(name, value), other} in left for other in run.items())
            return now, sum((name, value) in pair for pair in left)

        for name, values in settings.items():
            if name not in run:
                run[name] = max(values, key=lambda value: gain(name, value))
        left -= inside(run)
        runs.append({name: run[name] for name in settings})
    return runs


def pairs(settings: Settings) -> list[Pair]:
    """All pairs of values of two different settings."""
    return [
        frozenset({(a, x), (b, y)})
        for a, b in combinations(settings, 2)
        for x, y in product(settings[a], settings[b])
    ]


def inside(run: dict) -> set[Pair]:
    """The pairs that occur in one run."""
    return set(map(frozenset, combinations(run.items(), 2)))
