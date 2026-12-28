from collections import OrderedDict
from collections.abc import Callable, Hashable


class LruPool:
    """Keeps the pages that were used last, at most `places` of them."""

    def __init__(self, places: int, load: Callable[[Hashable], object]):
        """load(page) reads a page from the disk. hits and misses begin with 0."""
        self.places = places
        self.load = load
        self.pages: OrderedDict[Hashable, object] = (
            OrderedDict()
        )  # the last one used comes last
        self.hits = self.misses = 0

    def read(self, page: Hashable) -> object:
        """The content of the page, from the pool if it is there."""
        if page in self.pages:
            self.hits += 1
            self.pages.move_to_end(page)
        else:
            self.misses += 1
            content = self.load(page)
            if len(self.pages) == self.places:
                self.pages.popitem(last=False)
            self.pages[page] = content
        return self.pages[page]
