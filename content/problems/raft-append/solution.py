from dataclasses import dataclass, field


def append(follower: "Follower", message: "Append") -> "Reply":
    """Brings the log of the follower in line with the message of the leader."""
    if message.term < follower.term:
        return Reply(follower.term, False, 0)
    follower.term = message.term
    log, before = follower.log, message.before
    if before > len(log) or before > 0 and log[before - 1].term != message.before_term:
        return Reply(follower.term, False, min(before - 1, len(log)))
    for number, entry in enumerate(message.entries, before + 1):
        if number <= len(log) and log[number - 1].term != entry.term:
            del log[number - 1 :]
        if number > len(log):
            log.append(entry)
    equal = before + len(message.entries)
    follower.commit = max(follower.commit, min(message.commit, equal))
    return Reply(follower.term, True, equal)


# Ready to use:


@dataclass(frozen=True)
class Entry:
    """A command, and the term in which a leader put it into its log."""

    term: int
    command: str


@dataclass
class Follower:
    """What a follower knows."""

    term: int = 0
    log: list[Entry] = field(default_factory=list)
    commit: int = 0


@dataclass(frozen=True)
class Append:
    """A message of the leader: these entries come after the entry `before`."""

    term: int
    before: int
    before_term: int
    entries: list[Entry]
    commit: int


@dataclass(frozen=True)
class Reply:
    """The term of the follower, whether it agreed, and a number for the leader."""

    term: int
    ok: bool
    index: int
