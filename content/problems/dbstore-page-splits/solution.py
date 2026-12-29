from bisect import bisect, insort


def build(keys: list, room: int, append: bool = True) -> list[list]:
    """The lowest level of a B+ tree: pages of sorted keys, after all inserts."""
    pages: list[list] = []
    firsts: list = []  # the first key of each page
    for key in keys:
        if not pages:
            pages, firsts = [[key]], [key]
            continue
        at = max(bisect(firsts, key) - 1, 0)
        page = pages[at]
        insort(page, key)
        firsts[at] = page[0]
        if len(page) > room:
            largest = at == len(pages) - 1 and page[-1] == key
            cut = room if append and largest else (room + 1) // 2
            pages.insert(at + 1, page[cut:])
            firsts.insert(at + 1, page[cut])
            del page[cut:]
    return pages


def touched(pages: list[list], keys: list) -> int:
    """How many different pages these new keys belong into."""
    firsts = [page[0] for page in pages]
    return len({max(bisect(firsts, key) - 1, 0) for key in keys})
