def decode_bio(tags: list[str]) -> list[tuple[str, int, int]]:
    """The names in a list of tags like "B-PER", "I-PER" and "O",
    as triples (type, start, end), end excluded."""
    ...
