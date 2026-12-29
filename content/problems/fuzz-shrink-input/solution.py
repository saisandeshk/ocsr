from collections.abc import Callable


def shrink[T: (str, bytes, list)](data: T, fails: Callable[[T], bool]) -> T:
    """What is left of an input that fails when everything is taken away
    that is not needed for it. No single element of the result can go."""
    size = max(len(data) // 2, 1)
    while True:
        before, start = len(data), 0
        while start < len(data):
            rest = data[:start] + data[start + size :]
            if fails(rest):
                data = rest
            else:
                start += size
        if size > 1:
            size //= 2
        elif len(data) == before:
            return data
