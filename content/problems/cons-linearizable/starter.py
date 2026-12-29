from typing import NamedTuple


def explain(ops: list["Op"], initial: object = None) -> list[int] | None:
    """An order in which a single copy could have done the operations, or None."""
    ...


# Ready to use:


class Op(NamedTuple):
    """An operation of a client: when it was called and answered, and with what."""

    start: float
    end: float
    kind: str
    value: object
