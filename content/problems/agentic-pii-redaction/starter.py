import re


class Mask:
    """Hides addresses, cards and phone numbers behind names, and puts them back."""

    def __init__(self):
        ...

    def hide(self, text: str) -> str:
        """The text with a name in place of each value."""
        ...

    def show(self, text: str) -> str:
        """The text with the values in place of their names."""
        ...


# Ready to use:
KINDS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "CARD": re.compile(r"\b\d(?:[ -]?\d){12,18}\b"),
    "PHONE": re.compile(r"\+\d[\d -]{6,}\d"),
}
