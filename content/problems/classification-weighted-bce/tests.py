import numpy as np

from _load import load_solution

weighted_bce_loss = load_solution(__file__).weighted_bce_loss

P, Y = np.array([0.9, 0.2, 0.6, 0.3]), np.array([1, 0, 0, 1])
COSTS = -np.log([0.9, 0.8, 0.4, 0.3])  # of what happened


def test_equal_weights_are_the_ordinary_loss():
    assert np.isclose(weighted_bce_loss(P, Y, {0: 1.0, 1: 1.0}), COSTS.mean())


def test_each_example_counts_by_its_true_class():
    want = (5 * COSTS[0] + 2 * COSTS[1] + 2 * COSTS[2] + 5 * COSTS[3]) / 4
    assert np.isclose(weighted_bce_loss(P, Y, {0: 2.0, 1: 5.0}), want)


def test_what_the_model_says_does_not_change_the_weight():
    # It calls the honest payment a fraud, and is judged with the weight of honest ones.
    assert np.isclose(
        weighted_bce_loss(np.array([0.99]), np.array([0]), {0: 1.0, 1: 50.0}),
        -np.log(0.01),
    )


def test_a_weight_is_like_having_the_example_more_often():
    p, y = np.array([0.4, 0.2]), np.array([1, 0])
    often = weighted_bce_loss(
        np.array([0.4] * 3 + [0.2]), np.array([1, 1, 1, 0]), {0: 1.0, 1: 1.0}
    )
    assert np.isclose(weighted_bce_loss(p, y, {0: 1.0, 1: 3.0}) * 2, often * 4)


def test_a_weight_of_0_leaves_a_class_out():
    assert np.isclose(
        weighted_bce_loss(P, Y, {0: 0.0, 1: 1.0}), (COSTS[0] + COSTS[3]) / 4
    )


def test_the_best_single_number_moves():
    y, ps = np.array([0] * 9 + [1]), np.linspace(0.01, 0.99, 981)

    def best(weight):
        return ps[
            np.argmin(
                [weighted_bce_loss(np.full(10, p), y, {0: 1.0, 1: weight}) for p in ps]
            )
        ]

    assert np.isclose(best(1.0), 1 / 10, atol=2e-3) and np.isclose(
        best(10.0), 10 / 19, atol=2e-3
    )


def test_sure_and_wrong_is_finite():
    with np.errstate(all="raise"):
        got = weighted_bce_loss(
            np.array([0.0, 1.0]), np.array([1, 0]), {0: 1.0, 1: 2.0}
        )
    assert np.isclose(got, -1.5 * np.log(1e-12), rtol=1e-3)


def test_the_result_is_a_float_and_nothing_is_changed():
    p, y, weights = P.copy(), Y.copy(), {0: 1.0, 1: 2.0}
    assert type(weighted_bce_loss(p, y, weights)) is float
    assert np.array_equal(p, P) and np.array_equal(y, Y) and weights == {0: 1.0, 1: 2.0}
