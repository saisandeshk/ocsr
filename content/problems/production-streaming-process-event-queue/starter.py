class InOrder:
    """Hands on messages in the order of their numbers, however they arrive."""

    def __init__(self, room: int):
        """room: how many messages can wait at most."""
        ...

    def receive(self, number: int, message: object) -> list:
        """The messages that can be handled now that this one has come."""
        ...

    def missing(self) -> list[int]:
        """The numbers that others are waiting for."""
        ...
