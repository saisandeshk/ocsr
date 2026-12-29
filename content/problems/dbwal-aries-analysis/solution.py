from typing import NamedTuple


def analysis(log: list["Record"], start: int) -> tuple[dict, dict]:
    """The transaction table and the dirty page table as they were at the crash,
    from the checkpoint that begins at `start`."""
    transactions: dict[str, tuple[str, int]] = {}
    pages: dict[int, int] = {}
    seen: set[str] = set()  # also those that have ended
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
        if record.kind == "COMMIT":
            status = "committed"
        transactions[record.tx] = status, lsn
        if record.page is not None:
            pages.setdefault(record.page, lsn)
    return transactions, pages


def plan(transactions: dict, pages: dict) -> tuple[list[str], int | None]:
    """The transactions to take back, and the LSN at which the next pass begins."""
    losers = [tx for tx, (status, _) in transactions.items() if status == "running"]
    return sorted(losers), min(pages.values(), default=None)


# Ready to use:


class Record(NamedTuple):
    """An entry of the log. Its LSN is its place in the log, counted from 1."""

    kind: str
    tx: str | None = None
    page: int | None = None
    tables: tuple[dict, dict] | None = None
