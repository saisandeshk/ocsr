class Copy:
    """The value of one key at one of several copies, with siblings if needed."""

    def __init__(self, name: str):
        self.name = name
        self.seen: dict[str, int] = {}
        self.values: dict[tuple[str, int], object] = {}

    def get(self) -> tuple[list, dict[str, int]]:
        """All values that are valid, and the context of what was seen."""
        return [self.values[dot] for dot in sorted(self.values)], dict(self.seen)

    def put(self, value: object, context: dict[str, int]) -> None:
        """Takes a write that replaces everything that the context has seen."""
        self.values = {
            dot: v for dot, v in self.values.items() if not _has_seen(context, dot)
        }
        number = self.seen.get(self.name, 0) + 1
        self._see(context)
        self.seen[self.name] = number
        self.values[self.name, number] = value

    def merge(self, other: "Copy") -> None:
        """Takes over everything that the other copy knows."""
        mine, theirs = self.values, other.values
        self.values = {
            dot: v
            for dot, v in (mine | theirs).items()
            if (dot in theirs or not _has_seen(other.seen, dot))
            and (dot in mine or not _has_seen(self.seen, dot))
        }
        self._see(other.seen)

    def _see(self, context):
        for name, number in context.items():
            self.seen[name] = max(number, self.seen.get(name, 0))


def _has_seen(context, dot):
    """Whether the write with this name and number is part of the context."""
    return context.get(dot[0], 0) >= dot[1]
