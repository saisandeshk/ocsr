from collections import deque
from collections.abc import Callable
from itertools import count


class Publisher:
    """Tells everybody who is interested, without knowing them."""

    def __init__(self):
        self.handlers: dict[int, Callable[[object], None]] = {}
        self.numbers = count()
        self.waiting: deque = deque()
        self.busy = False

    def subscribe(self, handler: Callable[[object], None]) -> Callable[[], None]:
        """Enters a handler and returns a function that ends this subscription."""
        number = next(self.numbers)
        self.handlers[number] = handler

        def cancel():
            self.handlers.pop(number, None)

        return cancel

    def publish(self, event: object) -> None:
        """Calls all handlers with the event."""
        self.waiting.append(event)
        if self.busy:
            return
        self.busy, errors = True, []
        try:
            while self.waiting:
                self._distribute(self.waiting.popleft(), errors)
        finally:
            self.busy = False
        if errors:
            raise ExceptionGroup("some handlers have failed", errors)

    def _distribute(self, event, errors):
        """One event for all who are subscribed now."""
        for number in list(self.handlers):
            if number in self.handlers:
                try:
                    self.handlers[number](event)
                except Exception as error:
                    errors.append(error)
