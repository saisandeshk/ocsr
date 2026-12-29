from collections.abc import Sequence
from itertools import count
from typing import Any


class Memory:
    def __init__(self, frames: int) -> None:
        self.free = list(range(frames))
        self.values: dict[int, Any] = {}
        self.users: dict[int, int] = {}
        self.tables: dict[int, list[int]] = {}
        self.pids = count()
        self.copies = 0

    @property
    def used(self) -> int:
        return len(self.users)

    def start(self, values: Sequence[Any]) -> int:
        if len(values) > len(self.free):
            raise MemoryError("not enough free frames")
        return self._add([self._take(value) for value in values])

    def fork(self, pid: int) -> int:
        for frame in self.tables[pid]:
            self.users[frame] += 1
        return self._add(list(self.tables[pid]))

    def read(self, pid: int, page: int) -> Any:
        return self.values[self.tables[pid][page]]

    def write(self, pid: int, page: int, value: Any) -> None:
        frame = self.tables[pid][page]
        if self.users[frame] == 1:
            self.values[frame] = value
        else:
            self.tables[pid][page] = self._take(value)
            self.users[frame] -= 1
            self.copies += 1

    def exit(self, pid: int) -> None:
        for frame in self.tables.pop(pid):
            self.users[frame] -= 1
            if self.users[frame] == 0:
                del self.users[frame], self.values[frame]
                self.free.append(frame)

    def _add(self, table: list[int]) -> int:
        pid = next(self.pids)
        self.tables[pid] = table
        return pid

    def _take(self, value: Any) -> int:
        if not self.free:
            raise MemoryError("no free frame")
        frame = self.free.pop()
        self.values[frame], self.users[frame] = value, 1
        return frame
