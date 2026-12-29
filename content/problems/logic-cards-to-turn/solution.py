from collections.abc import Callable, Iterable

Card = tuple[str, object]


def implies(p: bool, q: bool) -> bool:
    """Whether "if p, then q" is true."""
    return not p or q


def state(
    rule: Callable[[object, object], bool],
    card: Card,
    fronts: Iterable,
    backs: Iterable,
) -> str:
    """Whether a card fulfills the rule: "kept" or "broken" if that is certain,
    "open" if it depends on the side that is not seen."""
    side, seen = card
    if side == "front":
        cases = {bool(rule(seen, back)) for back in backs}
    else:
        cases = {bool(rule(front, seen)) for front in fronts}
    return "open" if len(cases) == 2 else "kept" if True in cases else "broken"


def must_turn(
    rule: Callable[[object, object], bool],
    cards: list[Card],
    fronts: Iterable,
    backs: Iterable,
) -> list[int]:
    """The positions of the cards that have to be turned over to find out whether
    all of them fulfill the rule."""
    states = [state(rule, card, fronts, backs) for card in cards]
    if "broken" in states:
        return []
    return [i for i, s in enumerate(states) if s == "open"]
