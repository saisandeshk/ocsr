import random
from heapq import heappop, heappush
from math import inf

from _load import load_solution


class Timer:
    def __init__(self):
        self.wait = 1.0
        self.mean: float | None = None
        self.spread = 0.0

    def measure(self, trip: float) -> None:
        if self.mean is None:
            self.mean, self.spread = trip, trip / 2
        else:
            self.spread += (abs(trip - self.mean) - self.spread) / 4
            self.mean += (trip - self.mean) / 8
        self.wait = max(0.2, self.mean + 4 * self.spread)

    def double(self) -> None:
        self.wait = min(2 * self.wait, 60.0)


class Sender:
    def __init__(self, data: bytes, size: int, room: int):
        self.data, self.size, self.room = data, size, room
        self.timer, self.alarm = Timer(), inf
        self.window, self.limit = 10.0, inf
        self.base = self.next = self.highest = 0
        self.repeats = 0
        self.repair, self.repairing = -1, False
        self.missing = False
        self.times: dict[int, float] = {}

    def send(self, now: float) -> list[tuple[int, bytes]]:
        found = []
        if self.missing:
            found.append(self._piece(self.base, now))
            self.missing = False
        while self.next < len(self.data) and self._may_go():
            seq, piece = self._piece(self.next, now)
            found.append((seq, piece))
            self.next = seq + len(piece)
            self.highest = max(self.highest, self.next)
        if found and self.alarm == inf:
            self.alarm = now + self.timer.wait
        return found

    def _may_go(self) -> bool:
        end = min(self.next + self.size, len(self.data))
        on_the_line = self.next - self.base - self.repeats * self.size
        enough = on_the_line + self.size <= int(self.window) * self.size
        return enough and end <= self.base + self.room

    def _piece(self, seq: int, now: float) -> tuple[int, bytes]:
        """returns: a segment. After a repetition, no time noted before is of use."""
        piece = self.data[seq : seq + self.size]
        if seq < self.highest:
            self.times.clear()
        else:
            self.times[seq + len(piece)] = now
        return seq, piece

    def hear(self, now: float, ack: int, room: int) -> None:
        if ack < self.base:
            return
        self.room = room
        if ack > self.base:
            if ack in self.times:
                self.timer.measure(now - self.times[ack])
            self.base, self.next = ack, max(self.next, ack)
            self.repeats = 0
            self.repairing = self.repairing and ack < self.repair
            if self.repairing:
                self.missing = True
            else:
                self.window += 1 if self.window < self.limit else 1 / self.window
            self.alarm = now + self.timer.wait if ack < self.next else inf
        elif ack < self.next and (self.repairing or ack > self.repair):
            self.repeats += 1
            if self.repeats == 3 and not self.repairing:
                self._lost()
                self.window = self.limit
                self.missing = self.repairing = True

    def ring(self, now: float) -> None:
        self._lost()
        self.window = 1.0
        self.timer.double()
        self.next, self.repeats, self.alarm = self.base, 0, inf
        self.missing = self.repairing = False

    def _lost(self) -> None:
        self.limit = max(self.window / 2, 2.0)
        self.repair = self.highest


def transfer(
    sender: Sender,
    loss: float = 0.0,
    delay: float = 0.05,
    jitter: float = 0.0,
    seed: int = 0,
) -> tuple[bytes, float, int]:
    rng = random.Random(seed)
    room = sender.room
    receiver, got = load_solution("net-tcp-receiver").Receiver(0, room), b""
    now, sent, count, line = 0.0, 0, 0, []
    for _ in range(1_000_000):
        for piece in sender.send(now):
            sent += 1
            if rng.random() >= loss:
                arrival = now + delay + rng.random() * jitter
                heappush(line, (arrival, count := count + 1, piece, None))
        if not line and sender.alarm == inf:
            return got, now, sent
        if line and line[0][0] <= sender.alarm:
            now, _, piece, answer = heappop(line)
            if piece is None:
                sender.hear(now, *answer)
                continue
            answer = receiver.receive(*piece)
            got += receiver.read(room)
            if rng.random() >= loss:
                arrival = now + delay + rng.random() * jitter
                heappush(line, (arrival, count := count + 1, None, answer))
        else:
            now = sender.alarm
            sender.ring(now)
    raise RuntimeError("the transfer does not come to an end")
