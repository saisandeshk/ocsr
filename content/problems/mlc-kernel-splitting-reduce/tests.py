import time

import numpy as np

from _load import load_solution

tree_sum = load_solution(__file__).tree_sum


def by_hand(x, block):
    """Every addition by itself, in float32."""
    numbers, launches = [np.float32(v) for v in x], 0
    while len(numbers) > 1:
        sums = []
        for i in range(0, len(numbers), block):
            total = numbers[i]
            for v in numbers[i + 1 : i + block]:
                total = np.float32(total + v)
            sums.append(total)
        numbers, launches = sums, launches + 1
    return numbers[0], launches


def test_a_few_numbers_in_blocks_of_two():
    assert tree_sum(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), 2) == (15.0, 3)


def test_one_number_and_none_need_no_launch():
    assert tree_sum(np.array([7.0]), 4) == (7.0, 0) and tree_sum(np.array([]), 4) == (
        0.0,
        0,
    )


def test_the_launches_follow_from_the_size_of_the_blocks():
    assert [tree_sum(np.ones(n), 128)[1] for n in (2, 128, 129, 16_384, 16_385)] == [
        1,
        1,
        2,
        2,
        3,
    ]
    assert [tree_sum(np.ones(n), 10)[0] for n in (9, 10, 11, 1001)] == [9, 10, 11, 1001]


def test_every_addition_is_rounded_in_the_right_order():
    rng = np.random.default_rng(1)
    for n, block in ((37, 2), (100, 7), (333, 16), (64, 64), (65, 64)):
        x = (rng.normal(size=n) * 10.0 ** rng.integers(-3, 4, size=n)).astype(
            np.float32
        )
        assert tree_sum(x, block) == by_hand(x, block)


def test_the_result_is_a_float32():
    total, _ = tree_sum(np.arange(10.0), 3)
    assert total.dtype == np.float32 and total == 45


def test_ten_million_small_numbers_stay_near_the_truth():
    x = np.full(10_000_000, 0.1, dtype=np.float32)
    start = time.thread_time()
    total, launches = tree_sum(x, 128)
    assert abs(total - 1e6) < 10 and launches == 4
    assert time.thread_time() - start < 3


def test_the_numbers_that_are_passed_in_stay():
    x = np.arange(9, dtype=np.float32)
    tree_sum(x, 3)
    assert x.tolist() == list(range(9))
