def suspicious(text: str, phrases: list[str]) -> list[str]:
    """The phrases that occur in the text."""
    text = _plain(text)
    return [x for x in phrases if _plain(x) in text]


def risky(calls: list[str], tools: dict[str, set[str]]) -> list[tuple[int, int, int]]:
    """The calls that could carry something private out on a stranger's order,
    and what made them risky."""
    found, first = [], {}
    for i, name in enumerate(calls):
        if "sends" in tools[name] and "private" in first and "strangers" in first:
            found.append((i, first["private"], first["strangers"]))
        for what in tools[name]:
            first.setdefault(what, i)
    return found


def _plain(text: str) -> str:
    return " ".join(text.lower().split())
