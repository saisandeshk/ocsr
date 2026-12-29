from collections.abc import Callable

Pair = tuple[int, int]
Same = Callable[[Pair, Pair], bool]


def same_difference(p: Pair, q: Pair) -> bool:
    """Whether a - b and c - d are the same number, for p = (a, b) and q = (c, d)."""
    return p[0] + q[1] == q[0] + p[1]


def same_ratio(p: Pair, q: Pair) -> bool:
    """Whether a / b and c / d are the same number, for p = (a, b) and q = (c, d)."""
    return p[0] * q[1] == q[0] * p[1]


def classes(pairs: list[Pair], same: Same) -> list[list[Pair]]:
    """The pairs in groups that stand for the same number."""
    groups = []
    for pair in pairs:
        for group in groups:
            if same(group[0], pair):
                group.append(pair)
                break
        else:
            groups.append([pair])
    return groups


def two_answers(
    operation: Callable[[Pair, Pair], Pair], same: Same, pairs: list[Pair]
) -> tuple[Pair, Pair, Pair, Pair] | None:
    """Pairs p, q, r, s, where p is the same as r and q the same as s, for which the
    operation gives different numbers. None if there are none in the list."""
    groups = classes(pairs, same)
    for left in groups:
        for right in groups:
            p, q = left[0], right[0]
            want = operation(p, q)
            for r in left:
                for s in right:
                    if not same(want, operation(r, s)):
                        return p, q, r, s
    return None
