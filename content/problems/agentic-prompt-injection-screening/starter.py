def suspicious(text: str, phrases: list[str]) -> list[str]:
    """The phrases that occur in the text."""
    ...


def risky(calls: list[str], tools: dict[str, set[str]]) -> list[tuple[int, int, int]]:
    """The calls that could carry something private out on a stranger's order,
    and what made them risky."""
    ...
