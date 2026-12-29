from typing import NamedTuple


def redo(disk: dict, log: list["Record"], pages: dict[int, int]) -> None:
    """Makes all changes that are missing on the disk, whoever made them."""
    ...


def undo(disk: dict, log: list["Record"], transactions: dict) -> None:
    """Takes back all changes of the transactions that were running."""
    ...


# Ready to use:


class Record(NamedTuple):
    """An entry of the log. Its LSN is its place in the log, counted from 1."""

    kind: str
    tx: str | None = None
    prev: int | None = None
    page: int | None = None
    row: str | None = None
    add: int = 0
    undo_next: int | None = None
    tables: tuple[dict, dict] | None = None


def analysis(log: list[Record], start: int) -> tuple[dict, dict]:
    """The transaction table and the dirty page table as they were at the crash."""
    transactions, pages, seen = {}, {}, set()
    for lsn, record in enumerate(log[start - 1 :], start):
        if record.kind == "CHECKPOINT_END":
            known, dirty = record.tables
            transactions |= {tx: x for tx, x in known.items() if tx not in seen}
            for page, first in dirty.items():
                pages[page] = min(first, pages.get(page, first))
        if record.tx is None:
            continue
        seen.add(record.tx)
        if record.kind == "END":
            transactions.pop(record.tx, None)
            continue
        status, _ = transactions.get(record.tx, ("running", 0))
        status = "committed" if record.kind == "COMMIT" else status
        transactions[record.tx] = status, lsn
        if record.page is not None:
            pages.setdefault(record.page, lsn)
    return transactions, pages


def recover(disk: dict, log: list[Record], start: int) -> None:
    """All three passes, from the checkpoint that begins at `start`."""
    transactions, pages = analysis(log, start)
    redo(disk, log, pages)
    undo(disk, log, transactions)
