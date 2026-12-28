from typing import Any


def first_given(*values: Any) -> Any:
    """The first value that is not None, or None if there is none."""
    return next((value for value in values if value is not None), None)


def settings(*places: dict[str, Any]) -> dict[str, Any]:
    """Every key of any of the dictionaries, with the first value that is not None.

    The strongest place comes first.
    """
    keys = dict.fromkeys(key for place in places for key in place)
    return {key: first_given(*(place.get(key) for place in places)) for key in keys}
