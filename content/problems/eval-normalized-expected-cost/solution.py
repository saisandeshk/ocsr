import itertools

import numpy as np


def miss_share(p: float, miss_cost: float, false_cost: float) -> float:
    """How much of the largest possible damage comes from misses,
    for a share p of positive cases."""
    misses, alarms = p * miss_cost, (1 - p) * false_cost
    return misses / (misses + alarms)


def cost_lines(rates: np.ndarray, s: np.ndarray) -> np.ndarray:
    """The cost of each model at each place, (M, S).

    rates: (M, 2), miss rate and false alarm rate. s: (S,).
    """
    return rates[:, :1] * s + rates[:, 1:] * (1 - s)


def best_ranges(rates: np.ndarray) -> list[tuple[int, float, float]]:
    """(model, from, to) for each range of s, ascending from 0 to 1,
    in which one model is the cheapest."""
    cuts = [0.0, 1.0]
    for (m, f), (n, g) in itertools.combinations(rates.tolist(), 2):
        slope = (m - f) - (n - g)
        if slope and 0 < (g - f) / slope < 1:
            cuts.append((g - f) / slope)
    cuts = sorted(cuts)
    ranges: list[tuple[int, float, float]] = []
    start = 0.0
    for end in cuts[1:]:
        if end - start <= 1e-9:
            continue
        costs = cost_lines(rates, np.array([(start + end) / 2]))[:, 0]
        model = int(np.argmax(costs <= costs.min() + 1e-12))
        if ranges and ranges[-1][0] == model:
            start = ranges.pop()[1]
        ranges.append((model, start, end))
        start = end
    return [*ranges[:-1], (*ranges[-1][:2], 1.0)]
