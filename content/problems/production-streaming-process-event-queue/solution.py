class InOrder:
    """Hands on messages in the order of their numbers, however they arrive."""

    def __init__(self, room: int):
        """room: how many messages can wait at most."""
        self.room = room
        self.next = 0
        self.waiting: dict[int, object] = {}

    def receive(self, number: int, message: object) -> list:
        """The messages that can be handled now that this one has come."""
        if number > self.next and len(self.waiting) < self.room:
            self.waiting.setdefault(number, message)
        if number != self.next:
            return []
        ready = [message]
        self.next += 1
        while self.next in self.waiting:
            ready.append(self.waiting.pop(self.next))
            self.next += 1
        return ready

    def missing(self) -> list[int]:
        """The numbers that others are waiting for."""
        return [
            n
            for n in range(self.next, max(self.waiting, default=0))
            if n not in self.waiting
        ]
