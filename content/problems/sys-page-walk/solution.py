from typing import NamedTuple

SHIFTS = (39, 30, 21, 12)
PRESENT, WRITE, LARGE = 1 << 0, 1 << 1, 1 << 7
ADDRESS = (1 << 52) - (1 << 12)
READS = {1 << 12: 4, 1 << 21: 3, 1 << 30: 2}


class PageFault(Exception):
    pass


class Page(NamedTuple):
    virtual: int
    physical: int
    size: int
    writable: bool


def split(address: int) -> tuple[list[int], int]:
    return [address >> shift & 511 for shift in SHIFTS], address & 4095


def walk(memory: dict[int, int], root: int, address: int) -> Page:
    where, writable = root, True
    for shift, index in zip(SHIFTS, split(address)[0]):
        entry = memory.get(where + 8 * index, 0)
        if not entry & PRESENT:
            raise PageFault(f"no page at {address:#x}")
        writable = writable and bool(entry & WRITE)
        where = entry & ADDRESS
        if entry & LARGE and shift in (30, 21):
            break
    size = 1 << shift
    return Page(address & -size, where, size, writable)


class Tlb:
    def __init__(self, memory: dict[int, int], root: int, entries: int = 64) -> None:
        self.memory, self.root, self.entries = memory, root, entries
        self.pages: dict[tuple[int, int], Page] = {}
        self.reads = 0

    def translate(self, address: int, write: bool = False) -> int:
        page = self._find(address)
        if write and not page.writable:
            raise PageFault(f"no writing at {address:#x}")
        return page.physical + address - page.virtual

    def flush(self) -> None:
        self.pages.clear()

    def _find(self, address: int) -> Page:
        for size in READS:
            key = (address & -size, size)
            if key in self.pages:
                self.pages[key] = self.pages.pop(key)
                return self.pages[key]
        page = walk(self.memory, self.root, address)
        self.reads += READS[page.size]
        if len(self.pages) == self.entries:
            del self.pages[next(iter(self.pages))]
        self.pages[page.virtual, page.size] = page
        return page
