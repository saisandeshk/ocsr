import math


def seats(words: int, experts: int, factor: float) -> int:
    """The even share of the words for each expert, times the factor, rounded up."""
    return math.ceil(round(words * factor / experts, 9))


def lost_share(words: int, experts: int, factor: float) -> float:
    """The share of words without a seat, on average,
    if each goes to any expert with the same probability."""
    room = seats(words, experts, factor)
    turned_away = math.fsum(
        (n - room) * chance(n, words, 1 / experts) for n in range(room + 1, words + 1)
    )
    return experts * turned_away / words


def chance(n: int, words: int, p: float) -> float:
    """The probability that exactly n words come, each with the probability p."""
    if p == 1:
        return float(n == words)
    ways = math.lgamma(words + 1) - math.lgamma(n + 1) - math.lgamma(words - n + 1)
    return math.exp(ways + n * math.log(p) + (words - n) * math.log1p(-p))


def factor_for(words: int, experts: int, limit: float) -> float:
    """The smallest factor from 1.00, 1.01, 1.02,
    ... with which at most this share is lost."""
    percent = 100
    while lost_share(words, experts, percent / 100) > limit:
        percent += 1
    return percent / 100
