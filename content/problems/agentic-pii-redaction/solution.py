import re


class Mask:
    """Hides addresses, cards and phone numbers behind names, and puts them back."""

    def __init__(self):
        self.names: dict[tuple[str, str], str] = {}
        self.values: dict[str, str] = {}

    def hide(self, text: str) -> str:
        """The text with a name in place of each value."""
        for kind, pattern in KINDS.items():
            text = pattern.sub(lambda m, kind=kind: self._name(kind, m[0]), text)
        return text

    def show(self, text: str) -> str:
        """The text with the values in place of their names."""
        return re.sub(r"\[[A-Z]+_\d+\]", lambda m: self.values.get(m[0], m[0]), text)

    def _name(self, kind: str, value: str) -> str:
        if kind == "CARD" and not _is_card(value):
            return value
        plain = value.lower() if kind == "EMAIL" else re.sub(r"\D", "", value)
        if (kind, plain) not in self.names:
            number = 1 + sum(k == kind for k, _ in self.names)
            self.names[kind, plain] = f"[{kind}_{number}]"
            self.values[f"[{kind}_{number}]"] = value
        return self.names[kind, plain]


def _is_card(value: str) -> bool:
    digits = [int(x) for x in reversed(value) if x.isdigit()]
    twice = [2 * x - 9 * (x > 4) for x in digits[1::2]]
    return (sum(digits[::2]) + sum(twice)) % 10 == 0


# Ready to use:
KINDS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "CARD": re.compile(r"\b\d(?:[ -]?\d){12,18}\b"),
    "PHONE": re.compile(r"\+\d[\d -]{6,}\d"),
}
