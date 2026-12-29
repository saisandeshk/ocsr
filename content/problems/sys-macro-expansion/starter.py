import re

Macro = str | tuple[list[str], str]


def arguments(left: list[str]) -> tuple[list[list[str]], list[str]]:
    """The arguments of a call, from its "(" on, and the tokens behind its ")"."""
    ...


def expand(text: str, macros: dict[str, Macro]) -> str:
    """The text as the preprocessor hands it on, with one blank between two tokens."""
    ...


# Ready to use:


def tokens(text: str) -> list[str]:
    """The words, numbers, strings and signs of a text in C, in their order."""
    return re.findall(r'"[^"]*"|\w+|\+\+|--|&&|\|\||[<>=!]=|[^\s\w]', text)
