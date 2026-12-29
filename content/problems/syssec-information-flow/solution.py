class Monitor:
    """Sees every step, and remembers what each process may have learned."""

    def __init__(self, labels: dict[str, set[str]], clearance: dict[str, set[str]]):
        """What is in each file, and what each process may learn at all."""
        self.labels = {file: frozenset(label) for file, label in labels.items()}
        self.clearance = {p: frozenset(words) for p, words in clearance.items()}
        self.taint = dict.fromkeys(clearance, frozenset())

    def learn(self, process: str, words: frozenset[str]) -> bool:
        """Adds words to what a process knows, if it may know them."""
        if not words <= self.clearance[process]:
            return False
        self.taint[process] |= words
        return True

    def read(self, process: str, file: str) -> bool:
        """Whether the process may read the file. If so, it knows what is in it."""
        return self.learn(process, self.labels[file])

    def write(self, process: str, file: str) -> bool:
        """Whether the process may write to the file."""
        return self.taint[process] <= self.labels[file]

    def send(self, sender: str, receiver: str) -> bool:
        """Whether one process may send a message to another. If so, the second
        may know all that the first one knew."""
        return self.learn(receiver, self.taint[sender])
