from typing import NamedTuple


def analysis(log: list["Record"], start: int) -> tuple[dict, dict]:
    """The transaction table and the dirty page table as they were at the crash,
    from the checkpoint that begins at `start`."""
    ...


def plan(transactions: dict, pages: dict) -> tuple[list[str], int | None]:
    """The transactions to take back, and the LSN at which the next pass begins."""
    ...


# Ready to use:


class Record(NamedTuple):
    """An entry of the log. Its LSN is its place in the log, counted from 1."""

    kind: str
    tx: str | None = None
    page: int | None = None
    tables: tuple[dict, dict] | None = None
