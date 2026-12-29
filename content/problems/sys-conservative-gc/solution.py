from bisect import bisect_right
from collections.abc import Iterable


def mark(memory: list[int], blocks: dict[int, int], roots: Iterable[int]) -> set[int]:
    starts = sorted(blocks)
    reached: set[int] = set()
    words = list(roots)
    while words:
        word = words.pop()
        at = bisect_right(starts, word) - 1
        if at < 0:
            continue
        start = starts[at]
        end = start + blocks[start]
        if word < end and start not in reached:
            reached.add(start)
            words.extend(memory[start:end])
    return reached


def collect(memory: list[int], blocks: dict[int, int], roots: Iterable[int]) -> int:
    garbage = blocks.keys() - mark(memory, blocks, roots)
    return sum(blocks.pop(start) for start in garbage)
