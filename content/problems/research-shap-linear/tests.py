import numpy as np

from _load import load_solution

mod = load_solution(__file__)
linear_shares, by_group = mod.linear_shares, mod.by_group


def test_the_distance_from_the_mean_counts():
    X = np.array([[0.0, 1.0, 5.0], [2.0, 3.0, 5.0]])
    assert np.allclose(
        linear_shares(np.array([10.0, -1.0, 7.0]), X, np.array([3.0, 0.0, 5.0])),
        [20, 2, 0],
    )


def test_an_average_row_has_nothing_to_explain():
    X = np.random.default_rng(0).normal(size=(30, 4))
    assert np.allclose(linear_shares(np.arange(4.0), X, X.mean(axis=0)), 0)


def test_the_shares_add_up_to_the_difference():
    rng = np.random.default_rng(1)
    w, X, x = rng.normal(size=5), rng.normal(size=(40, 5)), rng.normal(size=5)
    assert np.isclose(linear_shares(w, X, x).sum(), w @ x - (X @ w).mean())


def test_equal_models_can_have_different_shares():
    rng = np.random.default_rng(2)
    a = rng.normal(size=100)
    X, x = np.stack([a, 2 * a], axis=1), np.array([3.0, 6.0])
    one, two = (linear_shares(np.array(w), X, x) for w in ([4.0, 0.0], [-2.0, 3.0]))
    assert not np.allclose(one, two)
    assert np.isclose(by_group(one, ["a", "a"])["a"], by_group(two, ["a", "a"])["a"])


def test_the_largest_group_comes_first():
    got = by_group(np.array([1.0, -5.0, 2.0, 0.5]), ["p", "q", "p", "r"])
    assert list(got.items()) == [("q", -5.0), ("p", 3.0), ("r", 0.5)]


def test_groups_can_cancel_out():
    got = by_group(np.array([4.0, 1.0, -4.0]), ["a", "b", "a"])
    assert list(got.items()) == [("b", 1.0), ("a", 0.0)]


def test_equally_large_groups_keep_their_order():
    assert list(by_group(np.array([-2.0, 2.0, 1.0, 1.0]), ["z", "a", "m", "m"])) == [
        "z",
        "a",
        "m",
    ]


def test_the_sums_are_plain_floats():
    assert all(
        type(v) is float for v in by_group(np.array([1.0, 2.0]), ["a", "b"]).values()
    )
