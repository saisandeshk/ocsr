from collections.abc import Callable

FIXED = {9, 19}
QUIET = {17, 18, 23, 28}


class Process:
    def __init__(self) -> None:
        self.pending: set[int] = set()
        self.ended: int | None = None
        self.blocked: set[int] = set()
        self.actions: dict[int, Callable[[Process], None] | str] = {}

    def handle(self, signal: int, action: "Callable[[Process], None] | str") -> None:
        if signal in FIXED:
            raise ValueError(f"signal {signal} always has its default action")
        self.actions[signal] = action

    def send(self, signal: int) -> None:
        self.pending.add(signal)
        self._deliver()

    def mask(self, signals: set[int]) -> set[int]:
        before, self.blocked = self.blocked, signals - FIXED
        self._deliver()
        return before

    def _deliver(self) -> None:
        while self.ended is None and (ready := self.pending - self.blocked):
            signal = min(ready)
            self.pending.remove(signal)
            action = self.actions.get(signal, "default")
            if callable(action):
                before, self.blocked = self.blocked, self.blocked | {signal}
                action(self)
                self.blocked = before
            elif action == "default" and signal not in QUIET:
                self.ended = signal
