import math


def alone_share(one: float, several: float, cards: int) -> float:
    """The share of the work that did not get faster,
    from the seconds of a step with one card and with several."""
    ...


def step_time(one: float, share: float, cards: int) -> float:
    """The seconds of a step with so many cards,
    if this share of the work does not get faster."""
    ...


def fewest_cards(one: float, share: float, limit: float) -> int | None:
    """The fewest cards with which a step takes at most `limit` seconds,
    or None if no number is enough."""
    ...
