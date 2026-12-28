from collections.abc import Iterable

END = object()


def merge(a: Iterable, b: Iterable) -> list:
    """All items of two sorted streams as one sorted list.

    Of equal items, those of a come first.
    """
    a, b, merged = iter(a), iter(b), []
    x, y = next(a, END), next(b, END)
    while x is not END and y is not END:
        if y < x:
            merged.append(y)
            y = next(b, END)
        else:
            merged.append(x)
            x = next(a, END)
    if x is not END:
        merged += [x, *a]
    if y is not END:
        merged += [y, *b]
    return merged
