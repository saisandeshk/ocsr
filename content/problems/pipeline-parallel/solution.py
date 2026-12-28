from bisect import bisect_left


def _fill(costs: list[int], stages: int, limit: int) -> list[int]:
    """As many layers for each stage, from the left, as the limit allows.

    Some may be left over at the end.
    """
    sizes, at = [], 0
    for stage in range(stages):
        most = len(costs) - (
            stages - stage - 1
        )  # leave a layer for each stage that follows
        start, total = at, 0
        while at < most and total + costs[at] <= limit:
            total += costs[at]
            at += 1
        sizes.append(at - start)
    return sizes


def split_layers(costs: list[int], stages: int) -> list[int]:
    """The number of layers in each stage, so that the most expensive stage costs
    as little as possible.

    costs: the time of each layer, in order.
    There are at least as many layers as stages.
    """
    limits = range(max(costs), sum(costs) + 1)
    best = bisect_left(
        limits, True, key=lambda limit: sum(_fill(costs, stages, limit)) == len(costs)
    )
    return _fill(costs, stages, limits[best])
