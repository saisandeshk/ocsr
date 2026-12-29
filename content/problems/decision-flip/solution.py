import math

Scores = dict[str, dict[str, float]]


def winner(scores: Scores, weights: dict[str, float]) -> str:
    """The option with the largest weighted sum."""
    return max(
        scores,
        key=lambda option: sum(w * scores[option][c] for c, w in weights.items()),
    )


def safe_range(
    scores: Scores, weights: dict[str, float], criterion: str
) -> tuple[float, float]:
    """Between which limits this weight can be moved without a new winner."""
    best = scores[winner(scores, weights)]
    low, high = 0.0, math.inf
    for other in scores.values():
        gain = {c: best[c] - other[c] for c in weights}
        rest = sum(weights[c] * gain[c] for c in weights if c != criterion)
        if gain[criterion] > 0:
            low = max(low, -rest / gain[criterion])
        elif gain[criterion] < 0:
            high = min(high, -rest / gain[criterion])
    return low, high


def closest_flip(scores: Scores, weights: dict[str, float]) -> tuple[str, float] | None:
    """The weight, and its limit, that is reached by the smallest relative change."""
    limits = [
        (abs(limit - weight) / weight, criterion, limit)
        for criterion, weight in weights.items()
        for limit in safe_range(scores, weights, criterion)
        if 0 < limit < math.inf
    ]
    return min(limits, key=lambda found: found[0])[1:] if limits else None
