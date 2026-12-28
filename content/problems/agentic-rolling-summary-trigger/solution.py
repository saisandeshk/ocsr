def fold(sizes: list[int], low: int, summary: int) -> int:
    """How many of the oldest messages a summary has to replace,
    so that at most `low` tokens are left."""
    rest = sum(sizes)
    if rest <= low:
        return 0
    for k, size in enumerate(sizes[:-1], 1):
        rest -= size
        if rest + summary <= low:
            return k
    raise ValueError("a summary and the last message are too long together")


def cost(sizes: list[int], high: int, low: int, summary: int) -> tuple[float, int]:
    """What reading a whole talk costs, and how often it was folded."""
    context, total, folds = [], 0.0, 0
    for size in sizes:
        before = sum(context)
        context.append(size)
        if before + size > high:
            context = [summary, *context[fold(context, low, summary) :]]
            total += sum(context)
            folds += 1
        else:
            total += before / 10 + size
    return total, folds
