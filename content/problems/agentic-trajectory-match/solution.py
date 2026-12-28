def fits(call: dict, pattern: dict) -> bool:
    """Whether a call uses the tool of the pattern and has all of its arguments,
    with equal values."""
    args = call["args"]
    return call["tool"] == pattern["tool"] and all(
        k in args and args[k] == v for k, v in pattern["args"].items()
    )


def met(calls: list[dict], required: list[dict]) -> int:
    """The largest number of required patterns that are met in their order,
    each by a call of its own."""
    best = [0] * (len(required) + 1)
    for call in calls:
        before = best[:]
        for j, pattern in enumerate(required, start=1):
            best[j] = max(before[j], best[j - 1], before[j - 1] + fits(call, pattern))
    return best[-1]


def review(calls: list[dict], required: list[dict], forbidden: list[dict]) -> dict:
    """The share of patterns "met", the places of the "broken" rules,
    and the number of "repeats"."""
    return {
        "met": met(calls, required) / len(required) if required else 1.0,
        "broken": [
            i
            for i, call in enumerate(calls)
            if any(fits(call, pattern) for pattern in forbidden)
        ],
        "repeats": sum(call in calls[:i] for i, call in enumerate(calls)),
    }
