import heapq


class Lock:
    """The lock of one table, with a fair line of those who wait."""

    def __init__(self):
        self.held: dict = {}
        self.line: dict = {}

    def ask(self, who: object, mode: str) -> bool:
        """True if `who` gets the lock at once. Otherwise `who` gets in line."""
        if _is_free(mode, [*self.held.values(), *self.line.values()]):
            self.held[who] = mode
            return True
        self.line[who] = mode
        return False

    def leave(self, who: object) -> list:
        """Takes `who` out, and returns those who get the lock now, in order."""
        self.held.pop(who, None)
        self.line.pop(who, None)
        old, self.line, lucky = self.line, {}, []
        for person, mode in old.items():
            if _is_free(mode, [*self.held.values(), *self.line.values()]):
                self.held[person] = mode
                lucky.append(person)
            else:
                self.line[person] = mode
        return lucky


def _is_free(mode, others):
    """Whether the mode gets along with all others."""
    return CONFLICTS[mode].isdisjoint(others)


# Ready to use:

CONFLICTS = {
    "read": {"change"},
    "write": {"index", "change"},
    "index": {"write", "change"},
    "change": {"read", "write", "index", "change"},
}


def simulate(requests: list[tuple]) -> list[float | None]:
    """How long each request (arrival, duration, mode, patience) waits for the lock,
    or None if it gives up."""
    lock, waited = Lock(), [None] * len(requests)
    events = [(request[0], 1, i, "ask") for i, request in enumerate(requests)]
    heapq.heapify(events)

    def start(i, now):
        arrival, duration, *_ = requests[i]
        waited[i] = round(now - arrival, 3)
        heapq.heappush(events, (now + duration, 0, i, "done"))

    while events:
        now, _, i, what = heapq.heappop(events)
        _, _, mode, patience = requests[i]
        if what == "ask" and lock.ask(i, mode):
            start(i, now)
        elif what == "ask" and patience is not None:
            heapq.heappush(events, (now + patience, 2, i, "give up"))
        elif what == "done" or (what == "give up" and waited[i] is None):
            for other in lock.leave(i):
                start(other, now)
    return waited
