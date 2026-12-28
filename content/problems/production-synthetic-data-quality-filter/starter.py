import re
from collections import Counter


def agreed(answers: list, needed: int):
    """The most frequent answer if at least `needed` attempts gave it and no other
    is as frequent, or None."""
    ...


def likeness(one: str, other: str) -> float:
    """The words that both texts have, divided by all words in either.

    Numbers do not count.
    """
    ...


def select(candidates: list[dict], needed: int, limit: float) -> list[dict]:
    """The candidates with an answer that is agreed on and a question unlike all before,
    with both of them."""
    ...
