import numpy as np
import pytest

from _load import load_solution

solve_linear = load_solution(__file__).solve_linear


def test_two_unknowns_by_hand():
    # x + 2y = 5, 3x + 4y = 11
    assert np.allclose(
        solve_linear(np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([5.0, 11.0])), [1, 2]
    )


def test_a_single_unknown():
    assert np.allclose(solve_linear(np.array([[4.0]]), np.array([10.0])), [2.5])


def test_a_zero_at_the_top_needs_another_row():
    A = np.array([[0.0, 2.0, 1.0], [1.0, 0.0, 0.0], [0.0, 0.0, 3.0]])
    assert np.allclose(solve_linear(A, np.array([7.0, 5.0, 9.0])), [5, 2, 3])


def test_a_zero_that_comes_up_later():
    # After the first step, the second row has a 0 in the second place.
    A = np.array([[4.0, 2.0, 1.0], [2.0, 1.0, 5.0], [1.0, 3.0, 2.0]])
    x = np.array([1.0, -2.0, 3.0])
    assert np.allclose(solve_linear(A, A @ x), x)


def test_a_tiny_number_at_the_top_does_no_harm():
    A = np.array([[1e-20, 1.0], [1.0, 1.0]])
    assert np.allclose(solve_linear(A, np.array([1.0, 2.0])), [1, 1])
    A = np.array([[1e-20, 1.0], [-1.0, 1.0]])
    assert np.allclose(solve_linear(A, np.array([1.0, 0.0])), [1, 1])
    A = np.array([[1.0, 2.0, 3.0], [2.0, 4.0 + 1e-13, 1.0], [4.0, 1.0, 1.0]])
    x = np.array([2.0, 3.0, -1.0])
    assert np.allclose(solve_linear(A, A @ x), x)


def test_agrees_with_numpy_on_larger_systems():
    rng = np.random.default_rng(0)
    for n in (3, 5, 20, 40):
        A, b = rng.normal(size=(n, n)), rng.normal(size=n)
        assert np.allclose(solve_linear(A, b), np.linalg.solve(A, b)), n


def test_equations_that_say_the_same_or_contradict():
    A = np.array([[1.0, 2.0], [2.0, 4.0]])
    for b in ([3.0, 6.0], [3.0, 7.0]):
        with pytest.raises(ValueError):
            solve_linear(A, np.array(b))


def test_a_pivot_exactly_at_the_limit_is_too_small():
    with pytest.raises(ValueError):
        solve_linear(np.array([[1e-12]]), np.array([1.0]))
    assert np.allclose(solve_linear(np.array([[2e-12]]), np.array([4e-12])), [2])


def test_whole_numbers_and_unchanged_inputs():
    A, b = np.array([[1, 2], [3, 4]]), np.array([4, 9])
    assert np.allclose(solve_linear(A, b), [1, 1.5])
    assert A.tolist() == [[1, 2], [3, 4]] and b.tolist() == [4, 9]
