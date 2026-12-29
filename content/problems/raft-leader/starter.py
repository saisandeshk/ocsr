from collections.abc import Iterable

from _load import load_solution


class Leader:
    """Sends its log to all others and finds out what is safe."""

    def __init__(self, others: Iterable[str], term: int, log: list["Entry"]):
        ...

    def add(self, command: str) -> int:
        """Appends a command and returns its number."""
        ...

    def message(self, name: str) -> "Append":
        """What this follower should get next."""
        ...

    def on_reply(self, name: str, reply: "Reply") -> None:
        """Takes note of how far a follower agrees."""
        ...


# Ready to use:

_raft = load_solution("raft-append")
Entry, Append, Reply = _raft.Entry, _raft.Append, _raft.Reply
