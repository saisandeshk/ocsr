def cheapest(plans: dict[str, tuple[float, float]]) -> list[tuple[str, float, float]]:
    """The plans that are the cheapest somewhere, as (name, start, end)."""
    winners: list[tuple[float, float, float, str]] = []
    for name, (fixed, price) in sorted(
        plans.items(), key=lambda p: (-p[1][1], p[1][0])
    ):
        start = 0.0
        while winners:
            begin, old_fixed, old_price, _ = winners[-1]
            start = max((fixed - old_fixed) / (old_price - price), 0.0)
            if start > begin:
                break
            winners.pop()
            start = 0.0
        winners.append((start, fixed, price, name))
    ends = [w[0] for w in winners[1:]] + [float("inf")]
    return [(w[3], w[0], end) for w, end in zip(winners, ends)]


def least_regret(
    plans: dict[str, tuple[float, float]], low: float, high: float
) -> tuple[str, float]:
    """The plan whose largest regret between the two loads is the smallest."""
    regret = dict.fromkeys(plans, 0.0)
    for x in (low, high):
        least = min(fixed + price * x for fixed, price in plans.values())
        for name, (fixed, price) in plans.items():
            regret[name] = max(regret[name], fixed + price * x - least)
    best = min(regret, key=regret.get)
    return best, regret[best]
