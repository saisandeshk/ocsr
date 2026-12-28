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
        ...

    def release(self, name: str) -> None:
        """Ends a conversation and frees its blocks."""
        ...
