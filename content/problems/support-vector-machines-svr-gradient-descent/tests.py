import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
epsilon_loss, flattest_line = mod.epsilon_loss, mod.flattest_line


def widest_miss(line, x, y):
    return max(abs(line[0] * a + line[1] - b) for a, b in zip(x, y))


def test_a_miss_within_the_tolerance_costs_nothing():
    got = epsilon_loss(np.array([1.0, 2.0, 5.0]), np.array([1.4, 2.5, 2.0]), 0.5)
    assert got == pytest.approx(2.5 / 3) and type(got) is float


def test_the_loss_does_not_ask_for_the_side():
    a, b = np.array([[1.0, 5.0], [0.0, 2.0]]), np.array([[3.0, 2.0], [0.0, 2.0]])
    assert epsilon_loss(a, b, 1.0) == epsilon_loss(b, a, 1.0) == pytest.approx(0.75)


def test_without_tolerance_two_points_give_their_line():
    got = flattest_line(np.array([1.0, 3.0]), np.array([2.0, 8.0]), 0.0)
    assert got == pytest.approx((3.0, -1.0)) and [type(v) for v in got] == [
        float,
        float,
    ]


def test_two_gates_are_passed_as_flat_as_possible():
    # From the top edge of the first gate, 1, to the bottom edge of the second one, 5.
    assert flattest_line(
        np.array([0.0, 4.0]), np.array([0.0, 6.0]), 1.0
    ) == pytest.approx((1.0, 1.0))
    # And the same going down.
    assert flattest_line(
        np.array([0.0, 4.0]), np.array([0.0, -6.0]), 1.0
    ) == pytest.approx((-1.0, -1.0))


def test_a_constant_is_enough_if_all_gates_have_a_common_height():
    got = flattest_line(np.array([0.0, 1.0, 2.0]), np.array([3.0, 5.0, 4.0]), 1.5)
    assert got == pytest.approx((0.0, 4.0))


def test_no_line_passes_a_zigzag():
    x, y = np.arange(4.0), np.array([0.0, 2.0, 0.0, 2.0])
    assert flattest_line(x, y, 0.99) is None
    # With 1 there is exactly one line: the constant 1.
    assert flattest_line(x, y, 1.0) == pytest.approx((0.0, 1.0))


def test_points_on_a_line_pass_without_tolerance():
    x = np.array([0.1, 0.7, 0.3, 1.9, 1.1])
    assert flattest_line(x, 3 * x - 2, 0.0) == pytest.approx((3.0, -2.0))


def test_the_order_of_the_points_does_not_matter():
    rng = np.random.default_rng(0)
    x = rng.permutation(20) * 0.5
    y = 0.8 * x + rng.uniform(-1, 1, size=20)
    order = np.argsort(x)
    assert flattest_line(x, y, 1.2) == pytest.approx(
        flattest_line(x[order], y[order], 1.2)
    )


def test_nothing_flatter_passes_and_the_line_does():
    rng = np.random.default_rng(1)
    for _ in range(20):
        x, slope = rng.normal(size=12) * 3, rng.normal() * 2
        y = slope * x + rng.uniform(-1, 1, size=12)
        a, b = flattest_line(x, y, 1.0)
        assert widest_miss((a, b), x, y) <= 1 + 1e-9
        flatter = y - 0.99 * a * x
        assert a == 0 or flatter.max() - flatter.min() > 2


def test_it_agrees_with_scikit_learn():
    svm = pytest.importorskip("sklearn.svm")
    rng = np.random.default_rng(2)
    x = np.arange(12.0)
    y = 0.5 * x + rng.uniform(-0.4, 0.4, size=12)
    model = svm.SVR(kernel="linear", C=1e4, epsilon=0.5, tol=1e-6).fit(x[:, None], y)
    assert flattest_line(x, y, 0.5) == pytest.approx(
        (model.coef_[0, 0], model.intercept_[0]), abs=1e-3
    )
