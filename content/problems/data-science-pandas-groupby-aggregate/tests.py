import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
factorize, group_mean = mod.factorize, mod.group_mean


def test_labels_are_numbered_as_they_appear():
    codes, uniques = factorize(["b", "a", "b", "c", "a"])
    assert codes.tolist() == [0, 1, 0, 2, 1] and uniques == ["b", "a", "c"]


def test_the_codes_lead_back_to_the_labels():
    labels = [(1, "x"), 7, None, 7, (1, "x"), "7"]
    codes, uniques = factorize(labels)
    assert [uniques[c] for c in codes] == labels and len(uniques) == 4


def test_the_labels_are_read_only_once():
    codes, uniques = factorize(c for c in "hello")
    assert codes.tolist() == [0, 1, 2, 2, 3] and uniques == list("helo")


def test_no_labels_give_no_codes():
    codes, uniques = factorize([])
    assert (
        codes.shape == (0,) and np.issubdtype(codes.dtype, np.integer) and uniques == []
    )


def test_the_mean_of_each_group():
    got = group_mean(np.array([1, 0, 1, 2]), np.array([2.0, 5.0, 4.0, -1.0]), 3)
    assert np.allclose(got, [5, 3, -1])


def test_gaps_do_not_count():
    got = group_mean(np.array([0, 0, 0, 1]), np.array([3.0, np.nan, 5.0, 8.0]), 2)
    assert np.allclose(got, [4, 8])


def test_a_group_without_numbers_is_a_gap():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = group_mean(np.array([0, 2, 0]), np.array([1.0, np.nan, 3.0]), 5)
    assert got.shape == (5,) and got[0] == 2 and np.isnan(got[1:]).all()


def test_it_agrees_with_the_slow_way():
    rng = np.random.default_rng(0)
    labels, values = rng.integers(0, 50, 3000), rng.normal(size=3000)
    values[rng.random(3000) < 0.1] = np.nan
    codes, uniques = factorize(labels.tolist())
    want = [np.nanmean(values[labels == u]) for u in uniques]
    assert np.allclose(group_mean(codes, values, len(uniques)), want)


def test_the_values_are_not_changed():
    v = np.array([np.nan, 1.0])
    group_mean(np.array([0, 0]), v, 1)
    assert np.isnan(v[0]) and v[1] == 1
