class Copy:
    """The value of one key at one of several copies, with siblings if needed."""

    def __init__(self, name: str):
        ...

    def get(self) -> tuple[list, dict[str, int]]:
        """All values that are valid, and the context of what was seen."""
        ...

    def put(self, value: object, context: dict[str, int]) -> None:
        """Takes a write that replaces everything that the context has seen."""
        ...

    def merge(self, other: "Copy") -> None:
        """Takes over everything that the other copy knows."""
        ...
