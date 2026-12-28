from collections import Counter


def divide(failures: list[dict], share: float) -> tuple[list, list]:
    """The ids for the training and the ids that are held back,
    the same share of each kind."""
    count = Counter(case["kind"] for case in failures)
    room = {kind: int(n * share) for kind, n in count.items()}
    train, held = [], []
    for case in failures:
        if room[case["kind"]] > 0:
            room[case["kind"]] -= 1
            train.append(case["id"])
        else:
            held.append(case["id"])
    return train, held


def verdict(before: dict, after: dict, trained: set) -> dict[str, float | None]:
    """What the training has done to the cases it has seen, to those it has not,
    and to what worked before."""

    def share(ids: list, right: bool) -> float | None:
        return sum(after[i] == right for i in ids) / len(ids) if ids else None

    failed = [i for i, ok in before.items() if not ok]
    return {
        "by heart": share([i for i in failed if i in trained], True),
        "learned": share([i for i in failed if i not in trained], True),
        "forgotten": share([i for i, ok in before.items() if ok], False),
    }
