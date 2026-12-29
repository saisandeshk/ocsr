from collections.abc import Iterable

from _load import load_solution


class Leader:
    """Sends its log to all others and finds out what is safe."""

    def __init__(self, others: Iterable[str], term: int, log: list["Entry"]):
        self.term = term
        self.log = list(log)
        self.commit = 0
        self.active = True
        self.match = {name: 0 for name in others}
        self.next = {name: len(log) + 1 for name in self.match}

    def add(self, command: str) -> int:
        """Appends a command and returns its number."""
        if self.active:
            self.log.append(Entry(self.term, command))
        return len(self.log)

    def message(self, name: str) -> "Append":
        """What this follower should get next."""
        before = self.next[name] - 1
        before_term = self.log[before - 1].term if before else 0
        return Append(self.term, before, before_term, self.log[before:], self.commit)

    def on_reply(self, name: str, reply: "Reply") -> None:
        """Takes note of how far a follower agrees."""
        self.active = self.active and reply.term <= self.term
        if not self.active:
            return
        if reply.ok:
            self.match[name] = max(self.match[name], reply.index)
            self.next[name] = max(self.next[name], self.match[name] + 1)
            self._confirm()
        else:
            self.next[name] = max(self.match[name], reply.index) + 1

    def _confirm(self):
        """Moves the commit number up to the last entry that is safe."""
        reached = sorted([*self.match.values(), len(self.log)])
        number = reached[(len(reached) - 1) // 2]
        if number and self.log[number - 1].term == self.term:
            self.commit = max(self.commit, number)


# Ready to use:

_raft = load_solution("raft-append")
Entry, Append, Reply = _raft.Entry, _raft.Append, _raft.Reply
