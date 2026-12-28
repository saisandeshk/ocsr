import random
import sys
import time

from _load import load_solution

mod = load_solution(__file__)
sift_down, heapify, largest = mod.sift_down, mod.heapify, mod.largest


def is_heap(h):
    return all(h[(i - 1) // 2] <= h[i] for i in range(1, len(h)))


def test_a_value_sinks_along_the_smaller_children():
    h = [9, 2, 1, 5, 6, 4, 3]
    assert sift_down(h, 0) == 2 and h == [1, 2, 3, 5, 6, 4, 9]


def test_a_value_that_is_in_its_place_stays():
    h = [1, 5, 5]
    assert sift_down(h, 0) == 0 and sift_down(h, 2) == 0 and h == [1, 5, 5]
    h = [2, 2, 3]
    assert sift_down(h, 0) == 0


def test_equal_children_take_the_left_one():
    h = [7, 3, 3]
    assert sift_down(h, 0) == 1 and h == [3, 7, 3]


def test_a_place_with_one_child():
    h = [5, 1]
    assert sift_down(h, 0) == 1 and h == [1, 5]
    h = [1, 9, 2, 4]
    assert sift_down(h, 1) == 1 and h == [1, 4, 2, 9]


def test_every_list_becomes_a_heap():
    rng = random.Random(1)
    for n in (0, 1, 2, 3, 10, 101, 1000):
        values = [rng.randint(0, 50) for _ in range(n)]
        h = values.copy()
        heapify(h)
        assert is_heap(h) and sorted(h) == sorted(values)


def test_building_takes_fewer_swaps_than_values():
    for n in (7, 100, 5000):
        assert heapify(list(range(n, 0, -1))) < n
    assert heapify([7, 6, 5, 4, 3, 2, 1]) == 4 and heapify(list(range(50))) == 0


def test_the_largest_values_in_order():
    assert largest(iter([5, 1, 9, 3, 9, 7]), 3) == [9, 9, 7] and largest([4, 8], 5) == [
        8,
        4,
    ]
    assert (
        largest([1, 2], 0) == []
        and largest([], 3) == []
        and largest([-5, -2, -9], 1) == [-2]
    )


def test_never_more_than_k_values_are_kept():
    class Value(int):
        alive = 0

        def __new__(cls, x):
            cls.alive += 1
            return super().__new__(cls, x)

        def __del__(self):
            type(self).alive -= 1

    most = 0

    def stream():
        nonlocal most
        rng = random.Random(2)
        for _ in range(5000):
            most = max(most, Value.alive)
            yield Value(rng.randint(0, 10**6))

    assert len(largest(stream(), 10)) == 10
    # Two more are on their way, in the stream and in the loop.
    assert most <= 13 or not hasattr(sys, "getrefcount")


def test_a_long_stream_is_quick():
    rng = random.Random(3)
    values = [rng.random() for _ in range(300_000)]
    start = time.thread_time()
    got = largest(iter(values), 100)
    assert time.thread_time() - start < 1 and got == sorted(values, reverse=True)[:100]
