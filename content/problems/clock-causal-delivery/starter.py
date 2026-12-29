from typing import NamedTuple


def relation(a: dict[str, int], b: dict[str, int]) -> str:
    """Whether the first message came before or after the second, or neither."""
    ...


class Member:
    """Shows each message only after everything that its sender had seen."""

    def __init__(self, name: str, names: list[str]):
        ...

    def send(self, text: str) -> "Message":
        """A new message to all others."""
        ...

    def receive(self, message: "Message") -> list["Message"]:
        """The messages that can be shown now, in order."""
        ...


# Ready to use:


class Message(NamedTuple):
    """A text, with what its sender had seen, itself included."""

    sender: str
    clock: dict[str, int]
    text: str
