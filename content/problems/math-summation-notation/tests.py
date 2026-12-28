import random

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sigma = _module.sigma
pair_sum = _module.pair_sum


class Counted(int):
    """A whole number that counts how often one like it is multiplied."""

    times = 0

    def __mul__(self, other):
        Counted.times += 1
        return int(self) * int(other)

    __rmul__ = __mul__


def by_definition(x):
    return sum(x[i] * x[j] for i in range(len(x)) for j in range(i + 1, len(x)))


def test_both_ends_are_included():
    assert sigma(lambda k: k, 1, 5) == 15
    assert sigma(lambda k: k * k, 3, 4) == 25


def test_one_term_and_none():
    assert sigma(lambda k: 10 * k, 7, 7) == 70
    assert sigma(lambda k: 10 * k, 5, 4) == 0


def test_the_index_may_be_negative_and_the_term_without_it():
    assert sigma(lambda k: k, -3, 2) == -3
    assert sigma(lambda k: 2, -3, 2) == 12


def test_the_pairs_of_three_numbers_by_hand():
    # 2 * 3 + 2 * 5 + 3 * 5
    assert pair_sum([2, 3, 5]) == 31


def test_one_number_has_no_pair():
    assert pair_sum([4]) == 0 and pair_sum([]) == 0


def test_agrees_with_the_loop_over_all_pairs():
    rng = random.Random(0)
    for n in (2, 3, 10, 41):
        x = [rng.randint(-20, 20) for _ in range(n)]
        assert pair_sum(x) == by_definition(x)


def test_floats_go_too():
    x = np.random.default_rng(1).normal(size=30).tolist()
    assert np.isclose(pair_sum(x), by_definition(x))


def test_large_whole_numbers_stay_exact():
    x = [10**9 + 7, 10**9 + 9, 3]
    assert pair_sum(x) == (10**9 + 7) * (10**9 + 9) + 3 * (2 * 10**9 + 16)


def test_the_work_grows_with_the_numbers_and_not_with_the_pairs():
    x = [Counted(i % 7) for i in range(400)]
    Counted.times = 0
    got = pair_sum(x)
    assert Counted.times <= 5 * 400
    assert got == by_definition([int(v) for v in x])


def test_the_list_stays_as_it_was():
    x = [3, 1, 2]
    pair_sum(x)
    assert x == [3, 1, 2]
