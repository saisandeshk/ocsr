from itertools import zip_longest


def broadcast_shapes(
    shape_a: tuple[int, ...], shape_b: tuple[int, ...]
) -> tuple[int, ...] | None:
    """The shape of a + b for arrays of these two shapes,
    or None when they do not fit together."""
    result = []
    for a, b in zip_longest(reversed(shape_a), reversed(shape_b), fillvalue=1):
        if a != b and 1 not in (a, b):
            return None
        result.append(b if a == 1 else a)  # not max(a, b): beside a 0, the 1 becomes 0
    return tuple(reversed(result))
