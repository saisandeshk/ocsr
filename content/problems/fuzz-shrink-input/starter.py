from collections.abc import Callable


def shrink[T: (str, bytes, list)](data: T, fails: Callable[[T], bool]) -> T:
    """What is left of an input that fails when everything is taken away
    that is not needed for it. No single element of the result can go."""
    ...
