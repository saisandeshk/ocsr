from heapq import heapify, heappop, heappush


class Lock:
    def __init__(self, policy: str) -> None:
        self.fair = policy == "fair"
        self.line: list[tuple[int, str]] = []
        self.inside: dict[int, str] = {}

    def arrive(self, who: int, kind: str) -> list[int]:
        self.line.append((who, kind))
        return self._admit()

    def leave(self, who: int) -> list[int]:
        del self.inside[who]
        return self._admit()

    def _next(self) -> tuple[int, str] | None:
        """returns: the one in the line who may enter now"""
        if "write" in self.inside.values() or not self.line:
            return None
        readers = (thread for thread in self.line if thread[1] == "read")
        first = self.line[0] if self.fair else next(readers, self.line[0])
        return None if first[1] == "write" and self.inside else first

    def _admit(self) -> list[int]:
        entered = []
        while thread := self._next():
            self.line.remove(thread)
            self.inside[thread[0]] = thread[1]
            entered.append(thread[0])
        return entered


def waits(requests: list[tuple[int, str, int]], policy: str) -> list[int]:
    lock, waited = Lock(policy), [0] * len(requests)
    LEAVE, ARRIVE = 0, 1
    events = [(time, ARRIVE, who) for who, (time, _, _) in enumerate(requests)]
    heapify(events)
    while events:
        now, what, who = heappop(events)
        kind = requests[who][1]
        for thread in lock.leave(who) if what == LEAVE else lock.arrive(who, kind):
            arrival, _, duration = requests[thread]
            waited[thread] = now - arrival
            heappush(events, (now + duration, LEAVE, thread))
    return waited
