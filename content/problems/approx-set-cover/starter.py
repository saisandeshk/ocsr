def greedy_cover(
    sets: list[set[int]], costs: list[float]
) -> tuple[list[int], dict[int, float]]:
    """(numbers of the chosen sets in their order, element → its share of a cost).

    It always takes the set with the lowest cost for each new element.
    """
    ...


def lower_bound(
    sets: list[set[int]], costs: list[float], price: dict[int, float]
) -> float:
    """What every choice that covers everything costs at least, by these prices."""
    ...


# Ready to use:


def trap(k: int) -> tuple[list[set[int]], list[float]]:
    """Two rows with 2**k - 1 elements each, and k columns with 2**k, 2**(k - 1), … 2
    elements, half of them from each row. Every set costs 1."""
    long = 2**k - 1
    sets, start = [set(range(long)), set(range(long, 2 * long))], 0
    for i in reversed(range(k)):
        part = range(start, start + 2**i)
        sets.append({*part, *(e + long for e in part)})
        start += 2**i
    return sets, [1.0] * len(sets)
