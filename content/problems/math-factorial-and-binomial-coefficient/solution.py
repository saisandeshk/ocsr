def choose(n: int, k: int) -> int:
    """The number of ways to choose k of n things, exactly."""
    if k > n:
        return 0
    ways = 1
    for i in range(min(k, n - k)):
        ways = ways * (n - i) // (i + 1)
    return ways


def chance(numbers: int, drawn: int, right: int) -> float:
    """The probability of exactly this many right ones on a ticket,
    if drawn out of numbers are drawn and marked."""
    good = choose(drawn, right) * choose(numbers - drawn, drawn - right)
    return good / choose(numbers, drawn)
