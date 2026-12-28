def truncate_at_stop(text: str, stops: list[str]) -> tuple[str, bool]:
    """The text before the stop that begins first, and True.

    Without any stop, the whole text and False.
    """
    places = [text.find(s) for s in stops if s and s in text]
    return (text[: min(places)], True) if places else (text, False)


def safe_emit_length(buffer: str, stops: list[str]) -> int:
    """How many characters from the front can be sent,
    when the end may be the beginning of a stop."""
    longest = max(map(len, stops), default=0)
    for k in range(min(len(buffer), longest - 1), 0, -1):
        if any(len(s) > k and s.startswith(buffer[-k:]) for s in stops):
            return len(buffer) - k
    return len(buffer)
