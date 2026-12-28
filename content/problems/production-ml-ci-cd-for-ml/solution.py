from collections.abc import Callable


def gate(
    rows: list[dict],
    truth: list,
    old: list,
    new: list,
    slices: dict[str, Callable[[dict], bool]],
    allowed: float,
) -> list[tuple[str, float, float]]:
    """Why the new model must not go out: where it is worse,
    with the accuracy of the old and of the new one."""

    def both(which: list[int]) -> tuple[float, float]:
        before, after = (
            sum(model[i] == truth[i] for i in which) / len(which)
            for model in (old, new)
        )
        return before, after

    before, after = both(list(range(len(rows))))
    reasons = [("all", before, after)] if after < before - 1e-9 else []
    for name, belongs in slices.items():
        if which := [i for i, row in enumerate(rows) if belongs(row)]:
            before, after = both(which)
            if before - after > allowed + 1e-9:
                reasons.append((name, before, after))
    return reasons
