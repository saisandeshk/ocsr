import heapq
from collections import deque
from collections.abc import Generator
from itertools import count


class Loop:
    """Runs many tasks in one thread, with a clock that jumps."""

    def __init__(self):
        self.now = 0.0
        self.queue = deque()
        self.asleep = []
        self.order = count()

    def start(self, generator: Generator) -> "Task":
        """Puts a new task at the end of the queue."""
        task = Task(generator)
        self.queue.append((task, None))
        return task

    def run(self) -> None:
        """Works until nobody can run and nobody sleeps."""
        while self.queue or self.asleep:
            if not self.queue:
                self.now = max(self.now, self.asleep[0][0])
                while self.asleep and self.asleep[0][0] <= self.now:
                    self.queue.append((heapq.heappop(self.asleep)[2], None))
            self._step(*self.queue.popleft())

    def _step(self, task, ended):
        """Lets a task go on, with the result of the one that it has waited for."""
        try:
            if ended and ended.error:
                wish = task.generator.throw(ended.error)
            else:
                wish = task.generator.send(ended.result if ended else None)
        except StopIteration as stop:
            task.result = stop.value
        except Exception as error:
            task.error = error
        else:
            if not isinstance(wish, Task):
                entry = self.now + wish, next(self.order), task
                heapq.heappush(self.asleep, entry)
            elif wish.done:
                self.queue.append((task, wish))
            else:
                wish.waiting.append(task)
            return
        task.done = True
        self.queue.extend((other, task) for other in task.waiting)


# Ready to use:


class Task:
    """A generator that is run by a loop."""

    def __init__(self, generator: Generator):
        self.generator = generator
        self.done = False
        self.result = None
        self.error: Exception | None = None
        self.waiting: list[Task] = []
