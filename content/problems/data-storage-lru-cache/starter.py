from collections.abc import Callable, Hashable


class LruPool:
    """Keeps the pages that were used last, at most `places` of them."""

    def __init__(self, places: int, load: Callable[[Hashable], object]):
        """load(page) reads a page from the disk. hits and misses begin with 0."""
        ...

    def read(self, page: Hashable) -> object:
        """The content of the page, from the pool if it is there."""
        ...
