import random

import pytest

from _load import load_solution

S = load_solution(__file__)
Leaf, Inner, build, between = S.Leaf, S.Inner, S.build, S.between


def ask(pages, root, low, high):
    """The answer, and the numbers of the pages that were read for it."""
    reads = []

    def read(number):
        assert number in range(len(pages)), f"there is no page {number}"
        reads.append(number)
        return pages[number]

    return between(read, root, low, high), reads


# Written by hand, with the pages in no order: 6 is the root,
# and the leaves are 4, 1, 5, 0, 3.
BY_HAND = [
    Leaf([40, 44], 3),
    Leaf([10, 12], 5),
    Inner([40, 50], [0, 3]),
    Leaf([50], None),
    Leaf([2, 6], 1),
    Leaf([20, 30], 0),
    Inner([2, 40], [7, 2]),
    Inner([2, 10, 20], [4, 1, 5]),
]


def test_a_few_keys_fit_into_one_leaf():
    assert build([4, 7], 3) == [Leaf([4, 7], None)]
    assert build([4, 7, 9], 3) == [Leaf([4, 7, 9], None)]
    assert build([], 3) == [Leaf([], None)]


def test_two_leaves_need_a_root():
    assert build(["a", "b", "c", "d"], 3) == [
        Leaf(["a", "b", "c"], 1),
        Leaf(["d"], None),
        Inner(["a", "d"], [0, 1]),
    ]


def test_levels_are_added_until_one_page_is_left():
    pages = build(range(10, 20), 2)
    assert pages[4:8] == [
        Leaf([18, 19], None),
        Inner([10, 12], [0, 1]),
        Inner([14, 16], [2, 3]),
        Inner([18], [4]),
    ]
    assert pages[8:] == [
        Inner([10, 14], [5, 6]),
        Inner([18], [7]),
        Inner([10, 18], [8, 9]),
    ]


def test_a_single_key_is_found_with_one_page_per_level():
    for key, way in [
        (2, [6, 7, 4]),
        (12, [6, 7, 1]),
        (20, [6, 7, 5]),
        (40, [6, 2, 0]),
        (50, [6, 2, 3]),
    ]:
        found, reads = ask(BY_HAND, 6, key, key)
        assert found == [key] and reads[:3] == way, (
            f"for the key {key}, the pages {reads} were read"
        )
        assert len(reads) <= 4


@pytest.mark.parametrize(
    "low, high, found, most",
    [
        (10, 40, [10, 12, 20, 30, 40], [6, 7, 1, 5, 0]),
        (7, 13, [10, 12], [6, 7, 4, 1, 5]),
        (0, 5, [2], [6, 7, 4]),
        (45, 99, [50], [6, 2, 0, 3]),
        (31, 39, [], [6, 7, 5, 0]),
        (13, 11, [], [6, 7, 1]),
        (60, 70, [], [6, 2, 3]),
    ],
)
def test_a_range_goes_from_leaf_to_leaf_and_stops(low, high, found, most):
    got, reads = ask(BY_HAND, 6, low, high)
    assert got == found
    assert reads == most[: len(reads)], (
        f"for {low} to {high}, the pages {reads} were read, and {most} are enough"
    )


def test_an_empty_index_has_no_answer():
    assert ask([Leaf([], None)], 0, 1, 5) == ([], [0])


def test_it_agrees_with_reading_everything():
    rng = random.Random(0)
    for _ in range(200):
        keys = sorted(rng.sample(range(200), rng.randrange(80)))
        pages = build(keys, rng.randrange(2, 7))
        low, high = rng.randrange(-5, 205), rng.randrange(-5, 205)
        assert ask(pages, len(pages) - 1, low, high)[0] == [
            k for k in keys if low <= k <= high
        ]


def test_a_million_keys_are_three_pages_deep():
    pages = build(range(0, 2_000_000, 2), 100)
    assert len(pages) == 10_101
    found, reads = ask(pages, 10_100, 1_234_566, 1_234_570)
    assert found == [1_234_566, 1_234_568, 1_234_570] and len(reads) == 3
