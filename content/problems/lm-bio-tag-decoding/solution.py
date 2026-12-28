def decode_bio(tags: list[str]) -> list[tuple[str, int, int]]:
    """The names in a list of tags like "B-PER", "I-PER" and "O",
    as triples (type, start, end), end excluded."""
    names = []
    kind, start = "", 0  # the open name; no type means that none is open
    for i, tag in enumerate([*tags, "O"]):  # one more, so that every name gets closed
        prefix, _, new = tag.partition("-")
        if prefix == "I" and new == kind:
            continue
        if kind:
            names.append((kind, start, i))
        kind, start = new, i
    return names
