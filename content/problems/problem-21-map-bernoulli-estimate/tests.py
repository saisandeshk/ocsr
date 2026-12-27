import numpy as np

from _load import load_solution

_module = load_solution(__file__)
map_estimate = _module.map_estimate
best_first = _module.best_first


def test_one_shop_by_hand():
    # 7 good and 1 bad, plus 2 good and 2 bad.
    assert np.allclose(map_estimate(np.array([7]), np.array([1]), 3, 3), [9 / 12])


def test_without_reviews_only_the_prior_speaks():
    none = np.array([0, 0])
    assert np.allclose(map_estimate(none, none, 9, 3), [0.8, 0.8])


def test_a_perfect_record_is_not_believed():
    got = map_estimate(np.array([1, 10, 1000]), np.array([0, 0, 0]), 2, 2)
    assert np.allclose(got, [2 / 3, 11 / 12, 1001 / 1002])


def test_the_estimate_is_the_highest_point_of_the_density():
    theta = np.linspace(0.0005, 0.9995, 1000)
    for g, s, a, b in ((3, 1, 2, 5), (0, 4, 1.5, 3), (20, 30, 8, 2)):
        log_density = (g + a - 1) * np.log(theta) + (s + b - 1) * np.log(1 - theta)
        got = map_estimate(np.array([g]), np.array([s]), a, b)[0]
        assert abs(got - theta[log_density.argmax()]) <= 0.0011, (g, s, a, b)


def test_many_good_reviews_beat_a_few_perfect_ones():
    good, bad = np.array([2, 450, 40]), np.array([0, 50, 40])
    assert best_first(good, bad, 5, 3).tolist() == [1, 0, 2]


def test_equal_estimates_stay_in_order():
    good, bad = np.array([1, 5, 1, 5, 1]), np.array([1, 0, 1, 0, 1])
    assert best_first(good, bad, 2, 2).tolist() == [1, 3, 0, 2, 4]


def test_nothing_is_changed():
    good, bad = np.array([3, 1]), np.array([0, 2])
    best_first(good, bad, 2, 2)
    assert good.tolist() == [3, 1] and bad.tolist() == [0, 2]
