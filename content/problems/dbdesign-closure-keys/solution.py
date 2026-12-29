from itertools import combinations

Rule = tuple[set[str], set[str]]


def closure(columns: set[str], rules: list[Rule]) -> set[str]:
    """All columns that these columns determine, themselves included."""
    known = set(columns)
    grows = True
    while grows:
        before = len(known)
        for left, right in rules:
            if left <= known:
                known |= right
        grows = len(known) > before
    return known


def keys(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """All smallest sets that determine every column of the table, the ones with
    fewer columns first."""
    added = set().union(*(right - left for left, right in rules))
    always = columns - added  # no rule brings them, so every key has them
    found: list[set[str]] = []
    for size in range(len(added) + 1):
        for more in combinations(sorted(added), size):
            key = always | set(more)
            if any(small <= key for small in found):
                continue
            if closure(key, rules) >= columns:
                found.append(key)
    return sorted(found, key=lambda key: (len(key), sorted(key)))
