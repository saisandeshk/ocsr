from typing import NamedTuple


def relation(a: dict[str, int], b: dict[str, int]) -> str:
    """Whether the first message came before or after the second, or neither."""
    names = a.keys() | b.keys()
    before = all(a.get(n, 0) <= b.get(n, 0) for n in names)
    after = all(b.get(n, 0) <= a.get(n, 0) for n in names)
    if before and after:
        return "same"
    return "before" if before else "after" if after else "concurrent"


class Member:
    """Shows each message only after everything that its sender had seen."""

    def __init__(self, name: str, names: list[str]):
        self.name = name
        self.clock = dict.fromkeys(names, 0)
        self.waiting: list["Message"] = []

    def send(self, text: str) -> "Message":
        """A new message to all others."""
        self.clock[self.name] += 1
        return Message(self.name, dict(self.clock), text)

    def receive(self, message: "Message") -> list["Message"]:
        """The messages that can be shown now, in order."""
        if message in self.waiting or self._was_shown(message):
            return []
        self.waiting.append(message)
        shown = []
        while (
            ready := next(filter(self._can_be_shown, self.waiting), None)
        ) is not None:
            self.waiting.remove(ready)
            self.clock[ready.sender] += 1
            shown.append(ready)
        return shown

    def _was_shown(self, message):
        return message.clock[message.sender] <= self.clock[message.sender]

    def _can_be_shown(self, message):
        return all(
            count <= self.clock[name] + (name == message.sender)
            for name, count in message.clock.items()
        )


# Ready to use:


class Message(NamedTuple):
    """A text, with what its sender had seen, itself included."""

    sender: str
    clock: dict[str, int]
    text: str
