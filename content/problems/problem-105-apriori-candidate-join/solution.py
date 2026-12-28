from itertools import combinations


def candidates(frequent: list[tuple]) -> list[tuple]:
    """The sets with one item more of which every part is frequent,
    in ascending order."""
    known = set(frequent)
    beginnings = {}
    for items in sorted(known):
        beginnings.setdefault(items[:-1], []).append(items[-1])
    joined = [
        (*start, a, b)
        for start, ends in beginnings.items()
        for a, b in combinations(ends, 2)
    ]
    return [
        items
        for items in joined
        if all(part in known for part in combinations(items, len(items) - 1))
    ]


def frequent_sets(baskets: list[list], min_count: int) -> dict[tuple, int]:
    """Every set that is in at least min_count baskets, and in how many."""
    baskets = [set(basket) for basket in baskets]
    found = {}
    level = [(item,) for item in sorted(set().union(*baskets))]
    while level:
        counts = {
            items: sum(basket.issuperset(items) for basket in baskets)
            for items in level
        }
        kept = {items: count for items, count in counts.items() if count >= min_count}
        found |= kept
        level = candidates(list(kept))
    return found
