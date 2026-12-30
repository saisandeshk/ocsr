from collections.abc import Callable, Iterable
from fractions import Fraction
from itertools import accumulate

Model = Callable[[list[int]], list[int]]
WHOLE = 1 << 64
HALF, QUARTER = WHOLE // 2, WHOLE // 4


def interval(symbols: Iterable[int], model: Model) -> tuple[Fraction, Fraction]:
    low, width, past = Fraction(0), Fraction(1), []
    for symbol in symbols:
        weights = model(past)
        width /= sum(weights)
        low += width * sum(weights[:symbol])
        width *= weights[symbol]
        past.append(symbol)
    return low, width


def part(width: int, weights: list[int], symbol: int) -> tuple[int, int]:
    """returns: where the part of this symbol begins, and how wide it is"""
    before, total = sum(weights[:symbol]), sum(weights)
    start = width * before // total
    return start, width * (before + weights[symbol]) // total - start


def doublings(low: int, width: int) -> tuple[list[int], int, int]:
    """returns: what is cut off before each doubling, and the interval after them"""
    cuts = []
    while True:
        if low + width <= HALF:
            cut = 0
        elif low >= HALF:
            cut = HALF
        elif low >= QUARTER and low + width <= HALF + QUARTER:
            cut = QUARTER
        else:
            return cuts, low, width
        cuts.append(cut)
        low, width = 2 * (low - cut), 2 * width


def encode(symbols: Iterable[int], model: Model) -> list[int]:
    low, width, waiting = 0, WHOLE, 0
    past, bits = [], []
    for symbol in symbols:
        start, width = part(width, model(past), symbol)
        if width == 0:
            raise ValueError(f"the model holds {symbol} for impossible")
        cuts, low, width = doublings(low + start, width)
        for cut in cuts:
            if cut == QUARTER:
                waiting += 1
            else:
                bit = cut // HALF
                bits += [bit] + waiting * [1 - bit]
                waiting = 0
        past.append(symbol)
    bit = int(low >= QUARTER)
    return bits + [bit] + (waiting + 1) * [1 - bit]


def decode(bits: Iterable[int], count: int, model: Model) -> list[int]:
    low, width, code = 0, WHOLE, 0
    rest, past = iter(bits), []
    for _ in range(64):
        code = 2 * code + next(rest, 0)
    while len(past) < count:
        weights = model(past)
        total = sum(weights)
        ends = (low + width * end // total for end in accumulate(weights))
        symbol = next(s for s, end in enumerate(ends) if code < end)
        start, width = part(width, weights, symbol)
        cuts, low, width = doublings(low + start, width)
        for cut in cuts:
            code = 2 * (code - cut) + next(rest, 0)
        past.append(symbol)
    return past


# Ready to use:


def counting(k: int, n: int) -> Model:
    """A model of n symbols that learns: it counts what has followed the last k symbols.

    returns: a new model, for one message
    """
    seen, table = 0, {}

    def model(past: list[int]) -> list[int]:
        nonlocal seen
        for i in range(seen, len(past)):
            weights = table.setdefault(tuple(past[max(0, i - k) : i]), [1] * n)
            weights[past[i]] += 2
        seen = len(past)
        return table.get(tuple(past[max(0, seen - k) :]), [1] * n)

    return model
