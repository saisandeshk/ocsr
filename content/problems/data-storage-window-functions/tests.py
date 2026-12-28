import random
import time

from _load import load_solution

number_rows = load_solution(__file__).number_rows


def test_without_ties_all_three_are_the_same():
    assert number_rows(["x"] * 4, [10, 40, 20, 30]) == ([4, 1, 3, 2],) * 3


def test_a_tie_shows_the_difference():
    row_number, rank, dense_rank = number_rows(["x"] * 5, [9, 7, 9, 7, 5])
    assert row_number == [1, 3, 2, 4, 5]
    assert rank == [1, 3, 1, 3, 5]
    assert dense_rank == [1, 2, 1, 2, 3]


def test_the_first_of_two_equal_rows_has_the_smaller_number():
    assert number_rows(["x"] * 3, [5, 5, 5]) == ([1, 2, 3], [1, 1, 1], [1, 1, 1])


def test_every_group_begins_with_one():
    row_number, rank, dense_rank = number_rows([1, 2, 1, 2, 3], [5, 5, 6, 5, 0])
    assert (
        row_number == [2, 1, 1, 2, 1]
        and rank == [2, 1, 1, 1, 1]
        and dense_rank == [2, 1, 1, 1, 1]
    )


def test_texts_can_be_numbered():
    assert number_rows(["x"] * 3, ["pear", "apple", "zucchini"])[0] == [2, 3, 1]


def test_without_rows_the_lists_are_empty():
    assert tuple(map(list, number_rows([], []))) == ([], [], [])


def test_it_agrees_with_counting_the_larger_ones():
    rng = random.Random(0)
    groups = [rng.choice("abc") for _ in range(300)]
    values = [rng.randrange(-20, 20) for _ in range(300)]
    row_number, rank, dense_rank = number_rows(groups, values)
    for i, (g, v) in enumerate(zip(groups, values)):
        larger = [w for h, w in zip(groups, values) if h == g and w > v]
        earlier = sum(h == g and w == v for h, w in zip(groups[:i], values[:i]))
        assert (row_number[i], rank[i], dense_rank[i]) == (
            1 + len(larger) + earlier,
            1 + len(larger),
            1 + len(set(larger)),
        )


def test_what_was_passed_in_stays():
    groups, values = ["b", "a"], [1, 2]
    number_rows(groups, values)
    assert groups == ["b", "a"] and values == [1, 2]


def test_many_rows_are_numbered_quickly():
    n = 50_000
    began = time.thread_time()
    row_number, rank, dense_rank = number_rows([0] * n, [i // 2 for i in range(n)])
    assert time.thread_time() - began < 2, (
        "is every row compared with every other one?"
    )
    assert (
        rank[0] == n - 1
        and dense_rank[0] == n // 2
        and sorted(row_number) == list(range(1, n + 1))
    )
