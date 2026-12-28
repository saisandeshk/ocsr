Step = tuple[str, str | None, str | None]


def plan(should: dict[str, str], now: dict[str, str]) -> list[Step]:
    """The steps (package, old, new), sorted by package, that turn now into should.

    None: not installed.
    """
    names = sorted(should.keys() | now.keys())
    steps = [(name, now.get(name), should.get(name)) for name in names]
    return [step for step in steps if step[1] != step[2]]


def apply(steps: list[Step], now: dict[str, str]) -> dict[str, str]:
    """The state after these steps, as a new dictionary.

    ValueError if a step expects another old version.
    """
    state = dict(now)
    for name, old, new in steps:
        if state.get(name) != old:
            raise ValueError(
                f"{name} is at {state.get(name)}, and the plan was made for {old}"
            )
        if new is None:
            del state[name]
        else:
            state[name] = new
    return state
