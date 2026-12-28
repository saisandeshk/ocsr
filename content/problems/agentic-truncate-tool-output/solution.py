def shorten(text: str, most: int, width: int = 200) -> str:
    """The text with at most `most` characters: long lines cut,
    and lines in the middle left out."""
    if len(text) <= most:
        return text
    lines = [x if len(x) <= width else x[: width - 1] + "…" for x in text.split("\n")]
    if len("\n".join(lines)) <= most:
        return "\n".join(lines)

    first = used = 0
    while used + len(lines[first]) + 1 <= most / 4:
        used += len(lines[first]) + 1
        first += 1

    def with_end(n: int) -> str:
        middle = f"[… {len(lines) - first - n} lines left out …]"
        return "\n".join([*lines[:first], middle, *lines[len(lines) - n :]])

    n = 0
    while len(with_end(n + 1)) <= most:
        n += 1
    return with_end(n)
