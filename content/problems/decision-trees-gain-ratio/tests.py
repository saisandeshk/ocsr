import math
import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gain_and_ratio, choose = mod.gain_and_ratio, mod.choose


import numpy as np
import pytest

LABELS = np.array([0] * 8 + [1] * 8)


def by_hand(column, labels):
    """The same with sums over a dictionary."""
    n, groups = len(column), {}
    for c, y in zip(column, labels):
        groups.setdefault(c, []).append(y)

    def h(values):
        return -sum(
            values.count(v) / len(values) * math.log2(values.count(v) / len(values))
            for v in set(values)
        )

    gain = h(list(labels)) - sum(len(g) / n * h(g) for g in groups.values())
    return gain, gain / h(list(column))


def test_a_column_that_knows_the_label():
    got = gain_and_ratio(np.array(list("xxxxyyyy")), np.array([1, 1, 1, 1, 0, 0, 0, 0]))
    assert got == pytest.approx((1.0, 1.0)) and [type(v) for v in got] == [float, float]


def test_a_number_for_each_row_gains_all_and_pays_for_it():
    assert gain_and_ratio(np.arange(16), LABELS) == pytest.approx((1.0, 0.25))


def test_uneven_groups_and_three_classes():
    rng = np.random.default_rng(0)
    for m in (2, 3, 6):
        column, labels = (
            rng.integers(0, m, size=40).tolist(),
            rng.choice(3, size=40, p=[0.2, 0.3, 0.5]).tolist(),
        )
        assert gain_and_ratio(np.array(column), np.array(labels)) == pytest.approx(
            by_hand(column, labels)
        )


def test_a_column_with_one_value_says_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert gain_and_ratio(np.array(["a"] * 16), LABELS) == (0, 0)


def test_an_unrelated_column_gains_nothing():
    assert gain_and_ratio(np.tile([0, 1], 8), LABELS) == pytest.approx((0.0, 0.0))


def test_the_number_does_not_win():
    good = np.where(np.arange(16) % 8 == 7, 1 - LABELS, LABELS)
    table = {
        "number": np.arange(16),
        "good": good,
        "nothing": np.tile([0, 1], 8),
        "constant": np.zeros(16),
    }
    assert choose(table, LABELS) == "good"


def test_only_columns_with_at_least_the_mean_gain_are_considered():
    # Gains of 1 and 0.456: the mean is 0.73, and only the number is left.
    good = np.where(np.arange(16) % 8 == 7, 1 - LABELS, LABELS)
    assert choose({"number": np.arange(16), "good": good}, LABELS) == "number"


def test_a_nearly_constant_column_does_not_win_either():
    # One row differs: a gain of 0.065 and a ratio of 0.19.
    # The better column has 0.189 and 0.189.
    rare = np.arange(16) == 15
    good = np.where(np.arange(16) % 8 >= 6, 1 - LABELS, LABELS)
    assert gain_and_ratio(rare, LABELS)[1] > gain_and_ratio(good, LABELS)[1]
    assert choose({"rare": rare, "good": good}, LABELS) == "good"


def test_of_equal_columns_the_first_is_taken():
    a = np.array(list("xxxxxxxxyyyyyyyy"))
    assert choose({"b": a, "a": a, "c": np.zeros(16)}, LABELS) == "b"
    assert choose({"only": np.zeros(16)}, LABELS) == "only"


def test_the_table_stays_as_it_is():
    table = {"a": np.array([2, 1, 2, 1])}
    choose(table, np.array([0, 1, 1, 1]))
    assert list(table) == ["a"] and table["a"].tolist() == [2, 1, 2, 1]
