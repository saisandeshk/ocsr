Turn = tuple[int, ...]


def cube() -> list[Turn]:
    """All turns of a cube, as permutations of the faces
    0 top, 1 bottom, 2 front, 3 back, 4 left, 5 right."""
    around, forward = (0, 1, 5, 4, 2, 3), (3, 2, 0, 1, 4, 5)
    turns = [(0, 1, 2, 3, 4, 5)]
    for g in turns:
        for h in (around, forward):
            both = tuple(g[i] for i in h)
            if both not in turns:
                turns.append(both)
    return turns


def _cycles(g: Turn) -> int:
    seen, count = set(), 0
    for i in range(len(g)):
        if i not in seen:
            count += 1
        while i not in seen:
            seen.add(i)
            i = g[i]
    return count


def paintings(group: list[Turn], colors: int) -> int:
    """How many paintings are different, if the turns of the group do not count."""
    return sum(colors ** _cycles(g) for g in group) // len(group)


def necklaces(beads: int, colors: int) -> int:
    """How many rings of beads are different, turned around and turned over."""
    n = beads
    turned = [tuple((i + r) % n for i in range(n)) for r in range(n)]
    over = [tuple((r - i) % n for i in range(n)) for r in range(n)]
    return paintings(turned + over, colors)
