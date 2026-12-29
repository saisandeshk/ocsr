class Shard:
    """One machine with a part of the data. All it knows after a crash is its log."""

    def __init__(self, log: list[tuple]):
        """The machine as its log says that it was."""
        ...

    def prepare(self, tx: str, writes: dict[str, int]) -> bool:
        """Whether this machine promises to do the writes if it is told to."""
        ...

    def finish(self, tx: str, commit: bool) -> None:
        """Does the writes that were promised, or forgets them."""
        ...

    def in_doubt(self) -> list[str]:
        """The transactions that were promised and have not ended."""
        ...


def transact(
    tx: str,
    work: dict[str, dict[str, int]],
    shards: dict[str, Shard],
    log: list[tuple],
) -> bool:
    """Does all writes on all machines, or none. Returns which of the two.

    work: name of a machine -> its writes. log: that of the coordinator.
    """
    ...


def recover(shards: dict[str, Shard], log: list[tuple]) -> None:
    """Ends all transactions that are in doubt, by the log of the coordinator."""
    ...
