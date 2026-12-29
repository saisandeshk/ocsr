class Shard:
    """One machine with a part of the data. All it knows after a crash is its log."""

    def __init__(self, log: list[tuple]):
        """The machine as its log says that it was."""
        self.log = log
        self.data: dict[str, int] = {}
        self.prepared: dict[str, dict[str, int]] = {}  # transaction -> its writes
        for what, tx, *rest in log:
            if what == "prepared":
                self.prepared[tx] = rest[0]
            else:
                self._settle(tx, what == "committed")

    def prepare(self, tx: str, writes: dict[str, int]) -> bool:
        """Whether this machine promises to do the writes if it is told to."""
        locked = {key for held in self.prepared.values() for key in held}
        if locked & writes.keys():
            return False
        self.log.append(("prepared", tx, dict(writes)))
        self.prepared[tx] = dict(writes)
        return True

    def finish(self, tx: str, commit: bool) -> None:
        """Does the writes that were promised, or forgets them."""
        if tx in self.prepared:
            self.log.append(("committed" if commit else "aborted", tx))
            self._settle(tx, commit)

    def in_doubt(self) -> list[str]:
        """The transactions that were promised and have not ended."""
        return list(self.prepared)

    def _settle(self, tx: str, commit: bool) -> None:
        writes = self.prepared.pop(tx)
        if commit:
            self.data |= writes


def transact(
    tx: str,
    work: dict[str, dict[str, int]],
    shards: dict[str, Shard],
    log: list[tuple],
) -> bool:
    """Does all writes on all machines, or none. Returns which of the two.

    work: name of a machine -> its writes. log: that of the coordinator.
    """
    commit = all(shards[name].prepare(tx, writes) for name, writes in work.items())
    if commit:
        log.append(("commit", tx))
    for name in work:
        shards[name].finish(tx, commit)
    return commit


def recover(shards: dict[str, Shard], log: list[tuple]) -> None:
    """Ends all transactions that are in doubt, by the log of the coordinator."""
    for shard in shards.values():
        for tx in shard.in_doubt():
            shard.finish(tx, ("commit", tx) in log)
