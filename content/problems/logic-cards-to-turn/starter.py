from collections.abc import Callable, Iterable

Card = tuple[str, object]


def implies(p: bool, q: bool) -> bool:
    """Whether "if p, then q" is true."""
    ...


def state(
    rule: Callable[[object, object], bool],
    card: Card,
    fronts: Iterable,
    backs: Iterable,
) -> str:
    """Whether a card fulfills the rule: "kept" or "broken" if that is certain,
    "open" if it depends on the side that is not seen."""
    ...


def must_turn(
    rule: Callable[[object, object], bool],
    cards: list[Card],
    fronts: Iterable,
    backs: Iterable,
) -> list[int]:
    """The positions of the cards that have to be turned over to find out whether
    all of them fulfill the rule."""
    ...
