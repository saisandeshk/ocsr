import time
from collections.abc import Callable


def total(f: Callable[[], object], calls: int, clock: Callable[[], float]) -> float:
    """The seconds for so many calls of f, one after the other,
    looking at the clock only twice."""
    start = clock()
    for _ in range(calls):
        f()
    return clock() - start


def enough_calls(
    f: Callable[[], object], clock: Callable[[], float], least: float
) -> int:
    """The first of 1, 2, 5, 10, 20, 50, 100, … calls that together take at least
    `least` seconds."""
    scale = 1
    while True:
        for k in (1, 2, 5):
            if total(f, k * scale, clock) >= least:
                return k * scale
        scale *= 10


def seconds_per_call(
    f: Callable[[], object],
    clock: Callable[[], float] = time.perf_counter,
    least: float = 0.02,
    repeats: int = 5,
) -> float:
    """How long one call takes when nothing disturbs it."""
    calls = enough_calls(f, clock, least)
    return min(total(f, calls, clock) for _ in range(repeats)) / calls


# Ready to use:


class Machine:
    """A machine to try it on. Its clock ticks only once in `tick` nanoseconds,
    and every so many calls something else runs in between, for `pause` nanoseconds."""

    def __init__(self, tick: int, every: int, pause: int):
        self.now = self.calls = 0
        self.tick, self.every, self.pause = tick, every, pause

    def clock(self) -> float:
        """The seconds since the start, as far as the clock can see."""
        return self.now // self.tick * self.tick / 1e9

    def work(self, nanoseconds: int) -> None:
        """Something that takes so long."""
        self.calls += 1
        self.now += nanoseconds + (self.pause if self.calls % self.every == 0 else 0)
