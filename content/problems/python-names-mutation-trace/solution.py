def run(steps: list[tuple]) -> tuple[dict[str, list], list[list[str]]]:
    """What every name holds after these steps, and which names share a list.

    steps: ("new", name, values), ("bind", name, other), ("copy", name, other)
    or ("append", name, value).
    """
    names: dict[str, list] = {}

    def object_of(name):
        if name not in names:
            raise NameError(f"name {name!r} is not defined")
        return names[name]

    for step in steps:
        match step:
            case ("new", name, values):
                names[name] = list(values)  # a list of our own, not the one in the step
            case ("bind", name, other):
                names[name] = object_of(other)
            case ("copy", name, other):
                names[name] = list(object_of(other))
            case ("append", name, value):
                object_of(name).append(value)
            case _:
                raise ValueError(f"there is no step {step!r}")

    labels: dict[int, list[str]] = {}
    for name in sorted(names):
        labels.setdefault(id(names[name]), []).append(name)
    return names, [group for group in labels.values() if len(group) > 1]
