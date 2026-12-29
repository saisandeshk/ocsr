import heapq
from collections import deque
from collections.abc import Generator
from itertools import count


class Loop:
    """Runs many tasks in one thread, with a clock that jumps."""

    def __init__(self):
        ...

    def start(self, generator: Generator) -> "Task":
        """Puts a new task at the end of the queue."""
        ...

    def run(self) -> None:
        """Works until nobody can run and nobody sleeps."""
        ...


# Ready to use:


class Task:
    """A generator that is run by a loop."""

    def __init__(self, generator: Generator):
        self.generator = generator
        self.done = False
        self.result = None
        self.error: Exception | None = None
        self.waiting: list[Task] = []
