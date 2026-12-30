import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
change, tax = mod.change, mod.tax


def pair(both, lost, won, neither):
    """Answers with so many questions of each kind."""
    b = np.array([True] * both + [True] * lost + [False] * won + [False] * neither)
    a = np.array([True] * both + [False] * lost + [True] * won + [False] * neither)
    return b, a


def test_only_the_questions_that_differ_count():
    loss, error = change(*pair(50, 30, 10, 10))
    assert loss == pytest.approx(20) and error == pytest.approx(np.sqrt(40 - 400 / 100))
    # More questions on which both agree change the unit and nothing else.
    loss, error = change(*pair(950, 30, 10, 10))
    assert loss == pytest.approx(2) and error == pytest.approx(
        np.sqrt(40 - 400 / 1000) / 10
    )


def test_the_number_of_questions_need_not_be_round():
    # Seven questions, two lost and one won.
    want = 100 / 7, 100 / 7 * np.sqrt(3 - 1 / 7)
    assert change(*pair(3, 2, 1, 1)) == pytest.approx(want)


def test_a_gain_is_a_negative_loss():
    b, a = pair(5, 2, 8, 5)
    assert change(b, a)[0] == pytest.approx(-30) and change(a, b)[0] == pytest.approx(
        30
    )
    assert change(b, a)[1] == pytest.approx(change(a, b)[1])


def test_equal_answers_have_no_loss_and_no_error():
    x = np.array([True, False, True])
    assert change(x, x) == (0, 0) and change(
        np.ones(4, bool), np.zeros(4, bool)
    ) == pytest.approx((100, 0))


def test_the_error_is_that_of_the_differences():
    rng = np.random.default_rng(1)
    b, a = rng.random(400) < 0.7, rng.random(400) < 0.6
    d = b.astype(float) - a
    assert change(b, a) == pytest.approx((100 * d.mean(), 100 * d.std() / 20))


def test_the_mean_counts_each_test_the_same():
    before = {"small": pair(0, 5, 0, 5)[0], "large": pair(900, 0, 100, 0)[0]}
    after = {"small": pair(0, 5, 0, 5)[1], "large": pair(900, 0, 100, 0)[1]}
    assert tax(before, after)[0] == pytest.approx((50 - 10) / 2)


def test_only_clear_losses_are_named_and_the_largest_first():
    cases = {
        "a": pair(500, 60, 10, 430),
        "b": pair(40, 6, 4, 50),
        "c": pair(50, 40, 2, 8),
        "d": pair(500, 10, 60, 430),
    }
    before, after = (
        {k: v[0] for k, v in cases.items()},
        {k: v[1] for k, v in cases.items()},
    )
    assert tax(before, after)[1] == ["c", "a"]


def test_two_errors_exactly_are_not_enough():
    # Four lost, none won, of very many: loss 4, error 2 in the limit.
    # With 4 of 4 lost, the error is 0.
    b, a = pair(0, 4, 0, 0)
    assert tax({"x": b}, {"x": a})[1] == ["x"]
    b, a = pair(10_000, 3, 0, 0)
    assert tax({"x": b}, {"x": a})[1] == []
    # Nothing has changed: the loss is 0, and so are two errors.
    assert tax({"x": b}, {"x": b}) == (0, [])
