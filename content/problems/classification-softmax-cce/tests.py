import numpy as np

from _load import load_solution

_module = load_solution(__file__)
softmax = _module.softmax
cce_loss = _module.cce_loss


def test_the_odds_come_from_the_differences():
    got = softmax(np.log([[1.0, 2.0, 5.0], [3.0, 3.0, 4.0]]))
    assert np.allclose(got, [[0.125, 0.25, 0.625], [0.3, 0.3, 0.4]])


def test_every_row_adds_up_to_1():
    Z = np.random.default_rng(0).normal(size=(4, 4)) * 5  # as many rows as classes
    assert np.allclose(softmax(Z).sum(axis=1), 1.0)


def test_large_scores_do_not_overflow():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        got = softmax(np.array([[1000.0, 0.0], [-1000.0, -1000.0], [-5000.0, 0.0]]))
    assert np.allclose(got, [[1, 0], [0.5, 0.5], [0, 1]])


def test_each_row_keeps_to_its_own_largest_score():
    # With the largest score of the whole table,
    # the second row would become 0 divided by 0.
    got = softmax(np.array([[2000.0, 2000.0], [0.0, np.log(3.0)]]))
    assert np.allclose(got, [[0.5, 0.5], [0.25, 0.75]])


def test_two_classes_are_a_sigmoid():
    z = np.linspace(-6, 6, 13)
    assert np.allclose(
        softmax(np.column_stack([np.zeros(13), z]))[:, 1], 1 / (1 + np.exp(-z))
    )


def test_the_loss_looks_at_the_right_class():
    P = np.array([[0.7, 0.2, 0.1], [0.3, 0.3, 0.4]])
    assert np.isclose(cce_loss(P, np.array([0, 2])), -(np.log(0.7) + np.log(0.4)) / 2)


def test_one_value_from_each_row_and_not_whole_columns():
    P = np.array([[0.9, 0.1], [0.2, 0.8], [0.5, 0.5]])
    assert np.isclose(cce_loss(P, np.array([0, 1, 0])), -np.log([0.9, 0.8, 0.5]).mean())


def test_who_knows_nothing_pays_ln_k():
    assert np.isclose(cce_loss(np.full((5, 10), 0.1), np.arange(5)), np.log(10))


def test_a_probability_of_0_costs_much_but_not_everything():
    with np.errstate(all="raise"):
        assert np.isclose(
            cce_loss(np.array([[1.0, 0.0]]), np.array([1])), -np.log(1e-12)
        )


def test_the_loss_is_a_float_and_nothing_is_changed():
    Z, y = np.array([[1, 2, 3], [3, 2, 1]]), np.array([2, 1])
    P = softmax(Z)
    before = P.copy()
    assert type(cce_loss(P, y)) is float
    assert np.array_equal(Z, [[1, 2, 3], [3, 2, 1]]) and np.array_equal(P, before)
