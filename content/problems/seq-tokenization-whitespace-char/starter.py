import re


def whitespace_tokenize(text: str) -> list[str]:
    """The pieces between white space, which is dropped."""
    ...


def char_tokenize(text: str) -> list[str]:
    """Every character by itself."""
    ...


def word_tokenize(text: str) -> list[str]:
    """Runs of letters, of digits and of other signs,
    each with one blank in front if there is one. Nothing is lost."""
    ...
