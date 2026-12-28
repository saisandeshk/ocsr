def replace_spans(text: str, changes: list[tuple[int, int, str]]) -> str:
    """The text with each text[start:stop] replaced by new,
    for changes (start, stop, new) against the text as it was."""
    pieces, used = [], 0
    for start, stop, new in sorted(changes):
        if start < used:
            raise ValueError(f"the change at {start} begins inside of another one")
        pieces += [text[used:start], new]
        used = stop
    pieces.append(text[used:])
    return "".join(pieces)
