import heapq


class OrderBook:
    """Matches buyers and sellers: the best price first,
    and at the same price whoever came first."""

    def __init__(self):
        self.left: dict[int, int] = {}
        self.lines: dict[str, list[tuple[int, int]]] = {"buy": [], "sell": []}
        self.count = 0

    def add(
        self, side: str, price: int, amount: int
    ) -> tuple[int, list[tuple[int, int, int]]]:
        """Match an order against the waiting ones, and let the rest wait.

        Its number, and its trades.
        """
        self.count += 1
        sign = -1 if side == "buy" else 1
        other, trades = "sell" if side == "buy" else "buy", []
        while amount and (top := self._top(other)):
            key, number = top
            # Keys are negative prices for bids, so in both cases the smallest key
            # is the best price.
            if abs(key) * sign < price * sign:
                break
            taken = min(amount, self.left[number])
            trades.append((abs(key), taken, number))
            amount -= taken
            self.left[number] -= taken
            if not self.left[number]:
                del self.left[number]
        if amount:
            self.left[self.count] = amount
            heapq.heappush(self.lines[side], (sign * price, self.count))
        return self.count, trades

    def cancel(self, number: int) -> bool:
        """Take a waiting order out. Whether it was still waiting."""
        return self.left.pop(number, None) is not None

    def best(self) -> tuple[int | None, int | None]:
        """The highest bid and the lowest offer that are waiting."""
        bid, offer = self._top("buy"), self._top("sell")
        return -bid[0] if bid else None, offer[0] if offer else None

    def _top(self, side: str) -> tuple[int, int] | None:
        line = self.lines[side]
        while line and line[0][1] not in self.left:
            heapq.heappop(line)
        return line[0] if line else None
