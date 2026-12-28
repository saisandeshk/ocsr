def cycles(n: int, sums: int, latency: int, per_cycle: int) -> int:
    """How many cycles n additions take if they are spread over so many sums."""
    begins: list[int] = []
    for i in range(n):
        after_same_sum = begins[i - sums] + latency if i >= sums else 0
        free_place = begins[i - per_cycle] + 1 if i >= per_cycle else 0
        begins.append(max(after_same_sum, free_place))
    return begins[-1] + latency if begins else 0


def enough(latency: int, per_cycle: int) -> int:
    """The smallest number of sums from which more of them bring nothing."""
    return latency * per_cycle
