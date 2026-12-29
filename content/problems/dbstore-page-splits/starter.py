from bisect import bisect, insort


def build(keys: list, room: int, append: bool = True) -> list[list]:
    """The lowest level of a B+ tree: pages of sorted keys, after all inserts."""
    ...


def touched(pages: list[list], keys: list) -> int:
    """How many different pages these new keys belong into."""
    ...
