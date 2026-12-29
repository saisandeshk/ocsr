from bisect import insort
from collections import deque


class Heap:
    def __init__(self, size: int, policy: str) -> None:
        self.policy = policy
        self.gaps = [(0, size)] if size else []
        self.blocks: dict[int, int] = {}

    def malloc(self, n: int) -> int | None:
        fits = [hole for hole in self.gaps if hole[1] >= n]
        if not fits:
            return None
        rank = {"first": 0, "best": 1, "worst": -1}[self.policy]
        address, length = min(fits, key=lambda hole: rank * hole[1])
        at = self.gaps.index((address, length))
        self.gaps[at : at + 1] = [(address + n, length - n)] if length > n else []
        self.blocks[address] = n
        return address

    def free(self, address: int) -> None:
        insort(self.gaps, (address, self.blocks.pop(address)))
        merged: list[tuple[int, int]] = []
        for start, length in self.gaps:
            if merged and sum(merged[-1]) == start:
                start, length = merged[-1][0], merged.pop()[1] + length
            merged.append((start, length))
        self.gaps = merged

    def holes(self) -> list[tuple[int, int]]:
        return list(self.gaps)


def decide(size: int, sizes: list[int], winner: str, loser: str) -> list[int] | None:
    def run(program: list[int]) -> list[list[int | None]]:
        """returns: for each malloc its size and its places in both heaps, 0 if freed"""
        heaps, blocks = [Heap(size, winner), Heap(size, loser)], []
        for step in program:
            if step > 0:
                blocks.append([step, *(heap.malloc(step) for heap in heaps)])
            else:
                for heap, place in zip(heaps, blocks[-step - 1][1:]):
                    heap.free(place)
                blocks[-step - 1][0] = 0
        return blocks

    queue: deque[list[int]] = deque([[]])
    seen = set()
    while queue:
        program = queue.popleft()
        blocks = run(program)
        if program and program[-1] > 0 and None in blocks[-1]:
            if blocks[-1][1] is not None:
                return program
            continue
        point = frozenset(tuple(block) for block in blocks if block[0])
        if point not in seen:
            seen.add(point)
            queue.extend([*program, n] for n in sizes)
            live = [k for k, block in enumerate(blocks, 1) if block[0]]
            queue.extend([*program, -k] for k in live)
    return None
