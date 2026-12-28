def fits(call: dict, pattern: dict) -> bool:
    """Whether a call uses the tool of the pattern and has all of its arguments,
    with equal values."""
    ...


def met(calls: list[dict], required: list[dict]) -> int:
    """The largest number of required patterns that are met in their order,
    each by a call of its own."""
    ...


def review(calls: list[dict], required: list[dict], forbidden: list[dict]) -> dict:
    """The share of patterns "met", the places of the "broken" rules,
    and the number of "repeats"."""
    ...
