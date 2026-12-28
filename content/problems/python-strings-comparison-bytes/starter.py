import unicodedata


def same_text(a: str, b: str) -> bool:
    """Whether two texts are the same for a reader, however accents are written,
    and without regard to capitals."""
    ...


def cut(text: str, limit: int) -> str:
    """The longest beginning of the text with at most `limit` bytes in UTF-8 that keeps
    each letter and its marks whole."""
    ...
