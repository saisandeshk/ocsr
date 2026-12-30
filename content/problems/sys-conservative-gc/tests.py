import random
import time

from _load import load_solution

mod = load_solution(__file__)
mark, collect = mod.mark, mod.collect


def test_a_root_reaches_the_block_it_points_to():
    memory, blocks = [0] * 30, {10: 3, 20: 2}
    assert mark(memory, blocks, [10]) == {10}
    assert mark(memory, blocks, [20, 10, 20]) == {10, 20}
    assert mark(memory, blocks, []) == set()
    roots = [20, 10]
    mark(memory, blocks, roots)
    assert roots == [20, 10] and blocks == {10: 3, 20: 2}


def test_every_word_of_a_block_counts_and_the_one_behind_it_does_not():
    memory, blocks = [0] * 30, {10: 3, 13: 1, 20: 2}
    reached = {word: mark(memory, blocks, [word]) for word in range(8, 24)}
    assert [w for w in reached if reached[w] == {10}] == [10, 11, 12]
    assert [w for w in reached if reached[w] == {13}] == [13]
    assert [w for w in reached if reached[w] == {20}] == [20, 21]
    assert sum(map(len, reached.values())) == 6


def test_words_that_are_no_address_are_numbers():
    memory, blocks = [0] * 30, {0: 2, 28: 2}
    assert mark(memory, blocks, [-1, 30, 10**30, -(10**9), 5]) == set()
    assert mark(memory, blocks, [-1, 0]) == {0}
    assert mark(memory, {}, [0, 5]) == set()


def test_pointers_are_followed_from_every_word_of_a_block():
    memory, blocks = [0] * 50, {10: 3, 20: 2, 30: 4, 40: 1}
    memory[12], memory[20], memory[33], memory[5] = 21, 32, 11, 40
    assert mark(memory, blocks, [10]) == {10, 20, 30}
    assert mark(memory, blocks, [33]) == {10, 20, 30}
    assert mark(memory, blocks, [40]) == {40}


def test_collect_removes_the_rest_and_counts_its_words():
    memory, blocks = [0] * 50, {10: 3, 20: 2, 30: 4, 40: 1}
    memory[10], memory[30], memory[33] = 40, 20, 30
    before = list(memory)
    assert collect(memory, blocks, [10]) == 6
    assert blocks == {10: 3, 40: 1}
    assert collect(memory, blocks, [10]) == 0
    assert collect(memory, blocks, [7]) == 4
    assert blocks == {} and memory == before


def test_a_ring_that_nobody_knows_is_garbage():
    memory, blocks = [0] * 40, {10: 2, 20: 2, 30: 2}
    memory[11], memory[21], memory[31] = 20, 10, 10
    assert collect(memory, blocks, [30]) == 0
    assert collect(memory, blocks, []) == 6


def test_random_heaps_agree_with_a_slow_search():
    rng = random.Random(4)
    for _ in range(40):
        memory = [rng.randrange(-20, 600) for _ in range(300)]
        blocks, at = {}, rng.randrange(5)
        while at < 280:
            blocks[at] = rng.randint(1, 8)
            at += blocks[at] + rng.choice([0, 0, 3, 20])
        owner = {a: s for s, n in blocks.items() for a in range(s, s + n)}
        roots = [rng.randrange(-20, 600) for _ in range(3)]
        reached = {owner[r] for r in roots if r in owner}
        for _ in blocks:
            words = [w for s in reached for w in memory[s : s + blocks[s]]]
            reached |= {owner[w] for w in words if w in owner}
        assert mark(memory, blocks, roots) == reached


def test_a_list_of_a_hundred_thousand_blocks_is_no_problem():
    n = 100_000
    order = list(range(10, 2 * n + 10, 2))
    random.Random(1).shuffle(order)
    memory, blocks = [0] * (2 * n + 10), dict.fromkeys(order, 2)
    for here, there in zip(order, order[1:]):
        memory[here + 1] = there
    begin = time.thread_time()
    assert len(mark(memory, blocks, [order[0]])) == n
    assert collect(memory, blocks, [order[n // 2]]) == n
    assert time.thread_time() - begin < 2
