import re


def render_chat(
    messages: list[dict[str, str]], add_generation_prompt: bool = False
) -> str:
    """A conversation as one text.

    Raises ValueError when a content contains a mark such as <|end|>.
    """
    ...


def split_on_specials(text: str, specials: list[str]) -> list[str]:
    """The text in pieces, with each special token by itself.

    Of several at one place, the longest.
    """
    ...
