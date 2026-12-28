from typing import Any


def first_given(*values: Any) -> Any:
    """The first value that is not None, or None if there is none."""
    ...


def settings(*places: dict[str, Any]) -> dict[str, Any]:
    """Every key of any of the dictionaries, with the first value that is not None.

    The strongest place comes first.
    """
    ...
