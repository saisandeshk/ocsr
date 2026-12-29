from collections import deque
from collections.abc import Callable
from itertools import count


class Publisher:
    """Tells everybody who is interested, without knowing them."""

    def __init__(self):
        ...

    def subscribe(self, handler: Callable[[object], None]) -> Callable[[], None]:
        """Enters a handler and returns a function that ends this subscription."""
        ...

    def publish(self, event: object) -> None:
        """Calls all handlers with the event."""
        ...
