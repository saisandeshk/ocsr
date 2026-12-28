from collections import Counter


def longer_wins(pairs: list[dict]) -> float | None:
    """The share of pairs of different length in which the longer answer was chosen."""
    votes = [d > 0 for d in map(difference, pairs) if d != 0]
    return sum(votes) / len(votes) if votes else None


def difference(pair: dict) -> int:
    return len(pair["chosen"]) - len(pair["rejected"])


def balanced(pairs: list[dict], width: int) -> list[dict]:
    """The pairs that stay if longer and shorter answers have to win equally often
    at every difference in length."""
    kind = lambda d: ((abs(d) - 1) // width, d > 0)
    counts = Counter(kind(d) for d in map(difference, pairs) if d != 0)
    room = {
        (group, longer): min(n, counts[group, not longer])
        for (group, longer), n in counts.items()
    }
    kept = []
    for pair in pairs:
        d = difference(pair)
        if d != 0:
            if room[kind(d)] == 0:
                continue
            room[kind(d)] -= 1
        kept.append(pair)
    return kept
