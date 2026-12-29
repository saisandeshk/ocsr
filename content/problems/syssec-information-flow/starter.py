class Monitor:
    """Sees every step, and remembers what each process may have learned."""

    def __init__(self, labels: dict[str, set[str]], clearance: dict[str, set[str]]):
        """What is in each file, and what each process may learn at all."""
        ...

    def read(self, process: str, file: str) -> bool:
        """Whether the process may read the file. If so, it knows what is in it."""
        ...

    def write(self, process: str, file: str) -> bool:
        """Whether the process may write to the file."""
        ...

    def send(self, sender: str, receiver: str) -> bool:
        """Whether one process may send a message to another. If so, the second
        may know all that the first one knew."""
        ...
