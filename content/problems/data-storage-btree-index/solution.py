from bisect import bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass


def build(keys: Sequence, size: int) -> list["Leaf | Inner"]:
    """All pages of an index on these sorted keys: the leaves first, the root last."""
    pages = [
        Leaf(list(keys[i : i + size]), i // size + 1) for i in range(0, len(keys), size)
    ] or [Leaf([], None)]
    pages[-1].next = None
    level = range(len(pages))
    while len(level) > 1:
        for i in range(0, len(level), size):
            children = list(level[i : i + size])
            pages.append(Inner([pages[child].keys[0] for child in children], children))
        level = range(level.stop, len(pages))
    return pages


def between(read: Callable[[int], "Leaf | Inner"], root: int, low, high) -> list:
    """All keys with low <= key <= high, in order. read(number) fetches a page."""
    page = read(root)
    while isinstance(page, Inner):
        child = max(0, bisect_right(page.keys, low) - 1)
        page = read(page.children[child])
    found = [key for key in page.keys if low <= key <= high]
    while page.next is not None and page.keys[-1] < high:
        page = read(page.next)
        found += [key for key in page.keys if key <= high]
    return found


# Ready to use:


@dataclass
class Leaf:
    keys: list
    next: int | None  # the number of the leaf with the following keys


@dataclass
class Inner:
    keys: list  # the smallest key under each child
    children: list[int]  # numbers of pages
