import heapq


class OrderBook:
    """Matches buyers and sellers: the best price first,
    and at the same price whoever came first."""

    def __init__(self):
        ...

    def add(
        self, side: str, price: int, amount: int
    ) -> tuple[int, list[tuple[int, int, int]]]:
        """Match an order against the waiting ones, and let the rest wait.

        Its number, and its trades.
        """
        ...

    def cancel(self, number: int) -> bool:
        """Take a waiting order out. Whether it was still waiting."""
        ...

    def best(self) -> tuple[int | None, int | None]:
        """The highest bid and the lowest offer that are waiting."""
        ...
