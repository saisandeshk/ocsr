import numpy as np

from _load import load_solution

linear = load_solution(__file__).linear


def test_one_number_through_one_line():
    assert np.allclose(
        linear(np.array([[3.0]]), np.array([[2.0]]), np.array([1.0])), [[7.0]]
    )


def test_two_features_are_added_up():
    got = linear(
        np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[10.0, 1.0]]), np.array([0.5])
    )
    assert np.allclose(got, [[12.5], [34.5]])


def test_a_square_matrix_is_turned_over_too():
    got = linear(np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[1.0, 0.0], [5.0, 1.0]]))
    assert np.allclose(got, [[1.0, 7.0], [3.0, 19.0]])


def test_the_result_always_has_two_axes():
    assert linear(np.ones((10, 4)), np.ones((1, 4)), np.array([0.5])).shape == (10, 1)
    assert linear(np.ones((1, 4)), np.ones((3, 4))).shape == (1, 3)


def test_each_output_has_its_own_constant():
    # As many examples as outputs: a bias on the wrong axis has a shape that fits.
    got = linear(np.zeros((3, 2)), np.zeros((3, 2)), np.array([10.0, 20.0, 30.0]))
    assert np.allclose(got, [[10.0, 20.0, 30.0]] * 3)


def test_without_a_constant_zero_stays_zero():
    assert np.array_equal(linear(np.zeros((2, 3)), np.ones((4, 3))), np.zeros((2, 4)))


def test_it_is_the_sum_of_the_formula():
    rng = np.random.default_rng(0)
    X, W, b = rng.normal(size=(5, 3)), rng.normal(size=(4, 3)), rng.normal(size=4)
    want = [
        [sum(X[n, d] * W[k, d] for d in range(3)) + b[k] for k in range(4)]
        for n in range(5)
    ]
    assert np.allclose(linear(X, W, b), want)


def test_nothing_is_changed():
    X, W, b = np.ones((2, 3)), np.ones((1, 3)), np.array([2.0])
    linear(X, W, b)
    assert (X == 1).all() and (W == 1).all() and b[0] == 2.0
