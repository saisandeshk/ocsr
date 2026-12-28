import unicodedata


def same_text(a: str, b: str) -> bool:
    """Whether two texts are the same for a reader, however accents are written,
    and without regard to capitals."""
    return _folded(a) == _folded(b)


def cut(text: str, limit: int) -> str:
    """The longest beginning of the text with at most `limit` bytes in UTF-8 that keeps
    each letter and its marks whole."""
    kept = len(text.encode()[:limit].decode(errors="ignore"))
    # If the first one that did not fit is a mark, its letter goes too,
    # with all marks between them.
    while 0 < kept < len(text) and unicodedata.combining(text[kept]):
        kept -= 1
    return text[:kept]


def _folded(text: str) -> str:
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", text).casefold())
