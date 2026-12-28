def parse_settings(text: str) -> dict[str, float]:
    """The settings of a text with a line "name = number" for each.

    Raises a ValueError that names the bad line.
    """
    settings: dict[str, float] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, equals, value = (part.strip() for part in line.partition("="))
        if not equals:
            raise ValueError(f"line {number}: {line} has no =")
        if name in settings:
            raise ValueError(f"line {number}: {name} was set before")
        try:
            settings[name] = float(value)
        except ValueError as problem:
            raise ValueError(
                f"line {number}: {name} = {value} is not a number"
            ) from problem
    return settings
