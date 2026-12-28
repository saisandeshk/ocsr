from collections.abc import Iterable


def sift_down(h: list, i: int) -> int:
    """Let the value at place i sink until none of its children is smaller.

    The number of swaps.
    """
    swaps = 0
    while (child := 2 * i + 1) < len(h):
        if child + 1 < len(h) and h[child + 1] < h[child]:
            child += 1
        if h[i] <= h[child]:
            break
        h[i], h[child] = h[child], h[i]
        i, swaps = child, swaps + 1
    return swaps


def heapify(h: list) -> int:
    """Turn a list into a heap in place. The number of swaps."""
    return sum(sift_down(h, i) for i in reversed(range(len(h) // 2)))


def largest(stream: Iterable, k: int) -> list:
    """The k largest values of a stream in descending order,
    with never more than k of them kept."""
    h: list = []
    for value in stream:
        if len(h) < k:
            h.append(value)
            if len(h) == k:
                heapify(h)
        elif k and value > h[0]:
            h[0] = value
            sift_down(h, 0)
    return sorted(h, reverse=True)
