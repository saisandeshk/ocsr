import numpy as np

from _load import load_solution

bce_loss = load_solution(__file__).bce_loss


def test_always_one_half_costs_ln_2():
    assert np.isclose(bce_loss(np.array([0.5, 0.5]), np.array([1.0, 0.0])), np.log(2))


def test_the_probability_of_what_happened_counts():
    assert np.isclose(bce_loss(np.array([0.8]), np.array([1.0])), -np.log(0.8))
    assert np.isclose(bce_loss(np.array([0.8]), np.array([0.0])), -np.log(0.2))


def test_the_mean_over_three_days():
    want = -(np.log(0.9) + np.log(0.8) + np.log(0.9)) / 3
    assert np.isclose(
        bce_loss(np.array([0.9, 0.8, 0.1]), np.array([1.0, 1.0, 0.0])), want
    )


def test_a_false_certainty_costs_more_than_a_doubt():
    y = np.array([1.0])
    costs = [bce_loss(np.array([p]), y) for p in (0.9, 0.5, 0.1, 0.01, 0.0001)]
    assert costs == sorted(costs) and costs[-1] > 9


def test_sure_and_right_costs_nothing():
    y = np.array([1.0, 0.0, 1.0])
    assert abs(bce_loss(y, y)) < 1e-9


def test_sure_and_wrong_costs_much_but_not_everything():
    with np.errstate(all="raise"):
        got = bce_loss(np.array([0.0, 1.0]), np.array([1.0, 0.0]))
    assert np.isclose(got, -np.log(1e-12), rtol=1e-3)


def test_any_shape_and_whole_numbers():
    p = np.array([[0.2, 0.7], [0.6, 0.4]])
    want = -np.log([0.8, 0.7, 0.6, 0.6]).mean()
    assert np.isclose(bce_loss(p, np.array([[0, 1], [1, 0]])), want)


def test_the_result_is_a_float():
    assert type(bce_loss(np.array([0.5]), np.array([1.0]))) is float


def test_the_probabilities_are_left_as_they_were():
    p, y = np.array([0.0, 1.0, 0.5]), np.array([0.0, 1.0, 1.0])
    bce_loss(p, y)
    assert np.array_equal(p, [0.0, 1.0, 0.5]) and np.array_equal(y, [0.0, 1.0, 1.0])
