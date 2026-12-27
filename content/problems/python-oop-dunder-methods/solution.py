from collections.abc import Iterator


class Span:
    """The stretch from start up to, but not including, stop."""

    def __init__(self, start: int, stop: int):
        if stop < start:
            raise ValueError(f"a span cannot end at {stop} and begin at {start}")
        self.start, self.stop = start, stop

    def __repr__(self) -> str:
        return f"Span({self.start}, {self.stop})"

    def __len__(self) -> int:
        return self.stop - self.start

    def __contains__(self, place: int) -> bool:
        return self.start <= place < self.stop

    def __iter__(self) -> Iterator[int]:
        return iter(range(self.start, self.stop))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Span):
            return NotImplemented
        return (self.start, self.stop) == (other.start, other.stop)

    def __hash__(self) -> int:
        return hash((self.start, self.stop))

    def __and__(self, other: "Span") -> "Span | None":
        if not isinstance(other, Span):
            return NotImplemented
        start, stop = max(self.start, other.start), min(self.stop, other.stop)
        return Span(start, stop) if start < stop else None
