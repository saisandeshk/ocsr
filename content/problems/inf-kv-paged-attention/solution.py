class Blocks:
    def __init__(self, total: int, block_size: int):
        self.block_size = block_size
        self.tables: dict[str, list[int]] = {}
        self.lengths: dict[str, int] = {}
        self.free = set(range(total))

    def append(self, name: str) -> list[str]:
        """Adds a token to a conversation.

        Returns who was sent away for it, in order.
        """
        table = self.tables.setdefault(name, [])
        length = self.lengths.setdefault(name, 0)
        gone = []
        if length % self.block_size == 0:  # the last block is full, or there is none
            while not self.free:
                newest = next(reversed(self.tables))
                self.release(newest)
                gone.append(newest)
                if newest == name:
                    return gone
            table.append(min(self.free))
            self.free.remove(table[-1])
        self.lengths[name] += 1
        return gone

    def release(self, name: str) -> None:
        """Ends a conversation and frees its blocks."""
        self.free.update(self.tables.pop(name))
        del self.lengths[name]
