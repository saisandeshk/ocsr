from itertools import product

import pytest

from _load import load_solution

_module = load_solution(__file__)
all_different = _module.all_different
how_many = _module.how_many


def test_two_values_out_of_ten():
    got = all_different(10, 2)
    assert got == pytest.approx(0.9) and isinstance(got, float)


def test_one_value_alone_has_no_pair():
    assert (
        all_different(365, 0) == 1
        and all_different(365, 1) == 1
        and all_different(1, 1) == 1
    )


def test_more_values_than_there_are_places():
    assert (
        all_different(365, 366) == 0
        and all_different(3, 10) == 0
        and all_different(1, 2) == 0
    )


def test_agrees_with_a_list_of_all_cases():
    for n in (1, 2, 4, 6):
        for k in range(1, 6):
            lists = list(product(range(n), repeat=k))
            want = sum(len(set(x)) == k for x in lists) / len(lists)
            assert all_different(n, k) == pytest.approx(want), (n, k)


def test_the_famous_answer_for_birthdays():
    assert 1 - all_different(365, 23) == pytest.approx(0.507297, abs=1e-6)
    assert how_many(365, 0.5) == 23 and how_many(365, 0.99) == 57


def test_counts_that_are_too_large_for_floats():
    assert all_different(1_000_000, 2000) == pytest.approx(0.13529013, abs=1e-7)


def test_the_number_is_the_smallest_one():
    for n in (2, 10, 1000, 50_000):
        for chance in (0.001, 0.1, 0.5, 0.9):
            k = how_many(n, chance)
            assert 1 - all_different(n, k) >= chance > 1 - all_different(n, k - 1), (
                n,
                chance,
            )


def test_a_pair_needs_at_least_two():
    assert how_many(10, 1e-9) == 2 and how_many(1, 0.5) == 2


def test_a_million_ids_many_times():
    assert [how_many(1_000_000, c / 100) for c in range(10, 100, 10)][4] == 1178
    assert isinstance(how_many(1_000_000, 0.5), int)
