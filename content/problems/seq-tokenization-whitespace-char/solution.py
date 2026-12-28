import re

PIECE = re.compile(r" ?[^\W\d_]+| ?\d+| ?(?:[^\w\s]|_)+|\s+(?!\S)|\s+")


def whitespace_tokenize(text: str) -> list[str]:
    """The pieces between white space, which is dropped."""
    return text.split()


def char_tokenize(text: str) -> list[str]:
    """Every character by itself."""
    return list(text)


def word_tokenize(text: str) -> list[str]:
    """Runs of letters, of digits and of other signs,
    each with one blank in front if there is one. Nothing is lost."""
    return PIECE.findall(text)
