def replace_spans(text: str, changes: list[tuple[int, int, str]]) -> str:
    """The text with each text[start:stop] replaced by new,
    for changes (start, stop, new) against the text as it was."""
    ...
