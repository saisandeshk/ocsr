import math
import random
import time

from _load import load_solution

mod = load_solution(__file__)
build, touched = mod.build, mod.touched


def slowly(keys, room, append):
    """The four steps, with a look at every page for every key."""
    pages = []
    for key in keys:
        smaller = [i for i, page in enumerate(pages) if page[0] < key]
        if not pages:
            pages.append([key])
            continue
        at = smaller[-1] if smaller else 0
        largest = all(key > k for page in pages for k in page)
        if len(pages[at]) < room:
            pages[at] = sorted([*pages[at], key])
        elif append and largest:
            pages.append([key])
        else:
            both = sorted([*pages[at], key])
            half = (room + 1) // 2
            pages[at : at + 1] = [both[:half], both[half:]]
    return pages


def test_keys_that_fit_into_one_page_are_sorted():
    assert build([5, 1, 3], 4) == [[1, 3, 5]]
    assert build([], 4) == [] and build([7], 2) == [[7]]


def test_a_full_page_is_split_in_the_middle():
    assert build([1, 2, 4, 5, 3], 4) == [[1, 2], [3, 4, 5]]
    assert build([1, 3, 4, 2], 3) == [[1, 2], [3, 4]]


def test_the_new_key_can_be_on_either_side_of_the_cut():
    assert build([10, 20, 30, 40, 50, 5], 5) == [[5, 10, 20], [30, 40, 50]]
    assert build([10, 20, 30, 40, 50, 45], 5) == [[10, 20, 30], [40, 45, 50]]


def test_rising_keys_leave_full_pages_behind():
    assert build([1, 2, 3, 4, 5, 6, 7], 3) == [[1, 2, 3], [4, 5, 6], [7]]
    assert build([1, 2, 3, 4, 5, 6, 7], 3, False) == [[1, 2], [3, 4], [5, 6, 7]]


def test_only_the_largest_key_of_all_is_an_exception():
    # 25 becomes the largest key of its page, but it is not the largest in the index.
    assert build([10, 20, 30, 40, 25], 2) == [[10], [20, 25], [30, 40]]
    # 8 belongs behind 3, and not to the 9.
    assert build([1, 2, 3, 9, 8], 3) == [[1, 2], [3, 8], [9]]


def test_falling_keys_go_to_the_front():
    assert build([9, 8, 7, 6, 5], 2) == slowly([9, 8, 7, 6, 5], 2, True)
    assert sum(build(list(range(100, 0, -1)), 6), []) == list(range(1, 101))


def test_random_keys_agree_with_the_slow_way():
    rng = random.Random(0)
    for room in (2, 3, 4, 5, 9):
        for append in (True, False):
            keys = rng.sample(range(1000), 120)
            assert build(keys, room, append) == slowly(keys, room, append)


def test_keys_can_be_texts():
    words = "the quick brown fox jumps over a lazy dog".split()
    assert build(words, 3) == slowly(words, 3, True)


def test_new_keys_are_counted_by_the_page_they_go_into():
    pages = [[10, 20], [30, 40], [50, 60]]
    assert touched(pages, []) == 0 and touched(pages, [1, 5, 11, 25]) == 1
    assert touched(pages, [31, 45, 49]) == 1 and touched(pages, [5, 35, 99]) == 3


def test_random_keys_fill_the_pages_to_the_logarithm_of_two():
    keys = random.Random(1).sample(range(10**9), 40_000)
    before, start = list(keys), time.thread_time()
    pages = build(keys, 50)
    assert time.thread_time() - start < 4
    assert abs(40_000 / (50 * len(pages)) - math.log(2)) < 0.02
    assert keys == before and sum(pages, []) == sorted(keys)
