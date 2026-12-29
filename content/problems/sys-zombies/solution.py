from itertools import chain


class Kernel:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.last = 1
        self.parent = {1: 0}
        self.status: dict[int, int] = {}

    def fork(self, parent: int) -> int:
        for pid in chain(range(self.last + 1, self.limit + 1), range(2, self.last + 1)):
            if pid not in self.parent:
                self.parent[pid], self.last = parent, pid
                return pid
        return -1

    def exit(self, pid: int, code: int) -> None:
        self._end(pid, (code & 0xFF) << 8)

    def kill(self, pid: int, signal: int) -> None:
        if pid not in self.status:
            self._end(pid, signal)

    def wait(self, pid: int) -> tuple[int, int] | None:
        if pid not in self.parent.values():
            raise ChildProcessError(f"process {pid} has no children")
        for child, status in self.status.items():
            if self.parent[child] == pid:
                self._forget(child)
                return child, status
        return None

    def zombies(self) -> list[int]:
        return sorted(self.status)

    def _end(self, pid: int, status: int) -> None:
        self.status[pid] = status
        for child in [c for c, p in self.parent.items() if p == pid]:
            self.parent[child] = 1
            if child in self.status:
                self._forget(child)
        if self.parent[pid] == 1:
            self._forget(pid)

    def _forget(self, pid: int) -> None:
        del self.parent[pid], self.status[pid]
