import random
from heapq import heappop, heappush
from math import inf

from _load import load_solution


class Timer:
    """How long to wait for an answer, from the round trips measured so far."""

    def __init__(self):
        self.wait = 1.0
        ...

    def measure(self, trip: float) -> None:
        """Takes the time of one round trip into account, in seconds."""
        ...

    def double(self) -> None:
        """Waits twice as long from now on, until something is measured again."""
        ...


class Sender:
    """The sending side of a TCP connection."""

    def __init__(self, data: bytes, size: int, room: int):
        self.room = room
        self.timer = Timer()
        self.alarm = inf
        self.window = 10.0
        ...

    def send(self, now: float) -> list[tuple[int, bytes]]:
        """returns: the segments that go on the line now, as (first byte, bytes)"""
        ...

    def hear(self, now: float, ack: int, room: int) -> None:
        """Takes an answer: the bytes before ack are there, and room more may come."""
        ...

    def ring(self, now: float) -> None:
        """The alarm has gone off: no answer has come for too long."""
        ...


# Ready to use:


def transfer(
    sender: Sender,
    loss: float = 0.0,
    delay: float = 0.05,
    jitter: float = 0.0,
    seed: int = 0,
) -> tuple[bytes, float, int]:
    """
    Runs a sender against a receiver. Segments and answers get lost with the
    probability loss, and take a time between delay and delay + jitter.
    returns: the bytes that have arrived, the seconds, and how many segments were sent
    """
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
