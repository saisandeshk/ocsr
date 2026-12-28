from collections.abc import Iterator


class Span:
    """The stretch from start up to, but not including, stop."""

    def __init__(self, start: int, stop: int):
        ...
