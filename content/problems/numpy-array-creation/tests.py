import numpy as np

from _load import load_solution

mod = load_solution(__file__)
with_gaps, add, survives = mod.with_gaps, mod.add, mod.survives

BIG = 2**53 + 1


def same(pair, numbers, known):
    assert pair[0].dtype == np.int64 and pair[1].dtype == bool
    assert pair[0].tolist() == numbers and pair[1].tolist() == known


def test_numbers_and_a_gap():
    same(with_gaps([3, None, 5]), [3, 0, 5], [True, False, True])


def test_large_numbers_keep_every_digit():
    same(
        with_gaps([BIG, None, -BIG, 4611686018427387903]),
        [BIG, 0, -BIG, 4611686018427387903],
        [True, False, True, True],
    )


def test_a_real_zero_is_no_gap():
    same(with_gaps([0, None, 0]), [0, 0, 0], [True, False, True])


def test_only_gaps_and_no_values():
    same(with_gaps([None, None]), [0, 0], [False, False])
    same(with_gaps([]), [], [])


def test_a_sum_is_known_if_both_parts_are():
    same(
        add(with_gaps([1, 2, None, None]), with_gaps([10, None, 30, None])),
        [11, 0, 0, 0],
        [True, False, False, False],
    )


def test_sums_of_large_numbers_are_exact():
    same(
        add(with_gaps([BIG, 1]), with_gaps([BIG + 1, 1])),
        [2 * BIG + 1, 2],
        [True, True],
    )


def test_which_numbers_a_float_can_hold():
    ids = np.array(
        [0, -5, 2**53 - 1, 2**53, 2**53 + 1, 2**53 + 2, 2**60, 2**60 + 64, -(2**53) - 1]
    )
    got = survives(ids)
    assert got.dtype == bool and got.tolist() == [int(float(int(x))) == x for x in ids]
    assert got.tolist() == [True, True, True, True, False, True, True, False, False]


def test_long_random_numbers_agree_with_python():
    ids = np.random.default_rng(0).integers(2**52, 2**58, size=2000)
    assert (
        survives(ids).tolist() == [int(float(x)) == x for x in ids.tolist()]
        and 0.02 < survives(ids).mean() < 0.5
    )


def test_nothing_that_came_in_is_changed():
    values, a, b = [1, None], with_gaps([1, 2]), with_gaps([None, 4])
    with_gaps(values)
    add(a, b)
    assert values == [1, None]
    same(a, [1, 2], [True, True])
    same(b, [0, 4], [False, True])
