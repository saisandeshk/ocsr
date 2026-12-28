class Stream:
    """Turns pieces of bytes into events, wherever the pieces were cut."""

    def __init__(self):
        """Nothing has come yet."""
        ...

    def feed(self, piece: bytes) -> list[str]:
        """The data of all events that are complete with this piece."""
        ...
