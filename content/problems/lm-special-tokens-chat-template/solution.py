import re

MARK = re.compile(r"<\|[A-Za-z_]+\|>")


def render_chat(
    messages: list[dict[str, str]], add_generation_prompt: bool = False
) -> str:
    """A conversation as one text.

    Raises ValueError when a content contains a mark such as <|end|>.
    """
    text = ""
    for message in messages:
        if mark := MARK.search(message["content"]):
            raise ValueError(f"a message contains {mark[0]}")
        text += f"<|{message['role']}|>\n{message['content']}<|end|>\n"
    return text + ("<|assistant|>\n" if add_generation_prompt else "")


def split_on_specials(text: str, specials: list[str]) -> list[str]:
    """The text in pieces, with each special token by itself.

    Of several at one place, the longest.
    """
    if not specials:
        return [text] if text else []
    longest_first = sorted(specials, key=len, reverse=True)
    pieces = re.split("(" + "|".join(map(re.escape, longest_first)) + ")", text)
    return [piece for piece in pieces if piece]
