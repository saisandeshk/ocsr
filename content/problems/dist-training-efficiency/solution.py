import math


def alone_share(one: float, several: float, cards: int) -> float:
    """The share of the work that did not get faster,
    from the seconds of a step with one card and with several."""
    return (cards * several / one - 1) / (cards - 1)


def step_time(one: float, share: float, cards: int) -> float:
    """The seconds of a step with so many cards,
    if this share of the work does not get faster."""
    return one * (share + (1 - share) / cards)


def fewest_cards(one: float, share: float, limit: float) -> int | None:
    """The fewest cards with which a step takes at most `limit` seconds,
    or None if no number is enough."""
    room = limit - one * share
    if room <= 0:
        return None
    return max(1, math.ceil(one * (1 - share) / room * (1 - 1e-9)))
