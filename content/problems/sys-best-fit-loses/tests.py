import random
from itertools import groupby, product

from _load import load_solution

mod = load_solution(__file__)
Heap, decide = mod.Heap, mod.decide


def with_holes(policy, lengths):
    """A heap whose holes have these lengths, with one byte in use between them."""
    heap = Heap(sum(lengths) + len(lengths) - 1, policy)
    blocks = [heap.malloc(n) for length in lengths for n in (length, 1)][:-1]
    for block in blocks[::2]:
        heap.free(block)
    return heap


def test_blocks_are_cut_from_the_beginning():
    heap = Heap(10, "first")
    assert heap.holes() == [(0, 10)]
    assert [heap.malloc(4), heap.malloc(5), heap.malloc(2)] == [0, 4, None]
    assert heap.holes() == [(9, 1)]
    assert heap.malloc(1) == 9
    assert heap.holes() == [] and heap.malloc(1) is None
    assert Heap(0, "best").holes() == []


def test_the_three_policies_choose_different_holes():
    lengths = [4, 7, 3, 7, 3, 2]
    places = {"first": 0, "best": 13, "worst": 5}
    for policy, place in places.items():
        heap = with_holes(policy, lengths)
        assert heap.holes() == [(0, 4), (5, 7), (13, 3), (17, 7), (25, 3), (29, 2)]
        assert heap.malloc(3) == place
        assert len(heap.holes()) == (5 if policy == "best" else 6)


def test_a_freed_block_joins_the_holes_on_both_sides():
    heap = Heap(8, "first")
    a, b, c, d = (heap.malloc(2) for _ in range(4))
    heap.free(a)
    heap.free(c)
    assert heap.holes() == [(0, 2), (4, 2)]
    assert heap.malloc(3) is None
    heap.free(b)
    assert heap.holes() == [(0, 6)]
    heap.free(d)
    assert heap.holes() == [(0, 8)]
    assert heap.malloc(8) == 0


def test_random_steps_agree_with_a_row_of_bytes():
    rng = random.Random(2)
    for policy in ("first", "best", "worst"):
        heap, row, blocks = Heap(60, policy), [False] * 60, {}
        for _ in range(400):
            if blocks and rng.random() < 0.45:
                at = rng.choice(list(blocks))
                heap.free(at)
                n = blocks.pop(at)
                row[at : at + n] = [False] * n
            elif (at := heap.malloc(n := rng.randint(1, 9))) is not None:
                assert not any(row[at : at + n])
                row[at : at + n], blocks[at] = [True] * n, n
            holes, start = [], 0
            for used, group in groupby(row):
                length = len(list(group))
                if not used:
                    holes.append((start, length))
                start += length
            assert heap.holes() == holes


def runs(program, size, policy):
    heap, places = Heap(size, policy), []
    for step in program:
        if step < 0:
            heap.free(places[-step - 1])
        else:
            places.append(heap.malloc(step))
            if places[-1] is None:
                return False
    return True


def test_each_policy_loses_to_the_other_one():
    for winner, loser in (("best", "first"), ("first", "best")):
        program = decide(6, [1, 2, 3], winner, loser)
        assert runs(program, 6, winner)
        assert not runs(program, 6, loser)
        assert runs(program[:-1], 6, loser)


def test_the_program_is_the_first_of_all_shortest_ones():
    def programs(length, sizes):
        def order(step):
            return (0, sizes.index(step)) if step > 0 else (1, -step)

        steps = [*sizes, *range(-1, -length, -1)]
        for program in sorted(
            product(steps, repeat=length), key=lambda p: [*map(order, p)]
        ):
            made, live = 0, set()
            for step in program:
                if step > 0:
                    made += 1
                    live.add(made)
                elif -step not in live:
                    break
                else:
                    live.remove(-step)
            else:
                yield list(program)

    def first(size, sizes, winner, loser):
        for length in range(1, 8):
            for p in programs(length, sizes):
                if runs(p, size, winner) and not runs(p, size, loser):
                    return p

    found = set()
    for sizes in ([1, 2, 3], [3, 2, 1], [2, 3, 1]):
        for loser in ("first", "worst"):
            program = decide(6, sizes, "best", loser)
            assert program == first(6, sizes, "best", loser)
            found.add(tuple(program))
    assert len(found) > 2


def test_no_program_can_decide_in_some_heaps():
    assert decide(6, [1, 2, 3], "best", "best") is None
    assert decide(9, [3], "first", "best") is None
    assert decide(2, [1, 2], "best", "first") is None
