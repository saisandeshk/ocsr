Shuffle = tuple[int, ...]


def then(p: Shuffle, q: Shuffle) -> Shuffle:
    """The shuffle "first p, then q"."""
    ...


def order(p: Shuffle) -> int:
    """How many repetitions of p bring all cards back."""
    ...


def group(shuffles: list[Shuffle]) -> set[Shuffle]:
    """All shuffles that can be made from the given ones."""
    ...


def cosets(whole: set[Shuffle], part: set[Shuffle]) -> list[frozenset[Shuffle]]:
    """The whole group, cut into the sets {then(h, g) for h in part}."""
    ...
