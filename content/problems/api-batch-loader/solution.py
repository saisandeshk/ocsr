import asyncio
from collections.abc import Awaitable, Callable, Hashable


class Loader:
    """Answers questions for single keys with as few calls of `fetch` as possible."""

    def __init__(self, fetch: Callable[[list], Awaitable[dict]]):
        self.fetch = fetch
        self.promises: dict[Hashable, asyncio.Future] = {}
        self.keys: list = []
        self.tasks: set[asyncio.Task] = set()

    async def load(self, key: Hashable) -> object:
        """The value of the key, or None if there is none."""
        if key not in self.promises:
            loop = asyncio.get_running_loop()
            self.promises[key] = loop.create_future()
            self.keys.append(key)
            if len(self.keys) == 1:
                task = loop.create_task(self._go())
                self.tasks.add(task)
                task.add_done_callback(self.tasks.discard)
        return await asyncio.shield(self.promises[key])

    async def _go(self):
        """Fetches everything that was asked for so far."""
        keys, self.keys = self.keys, []
        try:
            values = await self.fetch(list(keys))
        except Exception as error:
            for key in keys:
                promise = self.promises.pop(key)
                promise.set_exception(error)
                promise.exception()  # nobody has to look at it
        else:
            for key in keys:
                self.promises[key].set_result(values.get(key))
