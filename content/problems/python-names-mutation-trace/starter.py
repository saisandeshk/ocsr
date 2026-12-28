def run(steps: list[tuple]) -> tuple[dict[str, list], list[list[str]]]:
    """What every name holds after these steps, and which names share a list.

    steps: ("new", name, values), ("bind", name, other), ("copy", name, other)
    or ("append", name, value).
    """
    ...
