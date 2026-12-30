import numpy as np
from solution import descend, shortest, where_it_ends

rng = np.random.default_rng(0)
X, Y, START = rng.normal(size=(3, 8)), rng.normal(size=3), rng.normal(size=8)


def test_one_equation_with_two_unknowns():
    # 3 a + 4 b = 25: the point closest to 0 lies in the direction of (3, 4)
    np.testing.assert_allclose(
        shortest(np.array([[3.0, 4.0]]), np.array([25.0])), [3, 4]
    )


def test_it_is_a_solution_and_no_other_is_shorter():
    w = shortest(X, Y)
    np.testing.assert_allclose(X @ w, Y)
    for _ in range(50):
        z = rng.normal(size=8)
        z -= X.T @ np.linalg.solve(X @ X.T, X @ z)
        np.testing.assert_allclose(X @ (w + z), Y)
        assert np.linalg.norm(w + z) > np.linalg.norm(w)


def test_two_steps_of_descent_by_hand():
    x, y = np.array([[1.0, 1.0]]), np.array([2.0])
    # Error -2, so both go up by 0.2. Then the error is -1.6.
    np.testing.assert_allclose(descend(x, y, np.zeros(2), 0.1, 1), [0.2, 0.2])
    np.testing.assert_allclose(descend(x, y, np.zeros(2), 0.1, 2), [0.36, 0.36])


def test_from_zero_the_descent_finds_the_shortest():
    np.testing.assert_allclose(
        descend(X, Y, np.zeros(8), 0.05, 5000), shortest(X, Y), atol=1e-6
    )


def test_from_another_start_it_ends_where_it_was_said():
    np.testing.assert_allclose(
        descend(X, Y, START, 0.05, 5000), where_it_ends(X, Y, START), atol=1e-6
    )


def test_the_end_is_the_solution_closest_to_the_start():
    end = where_it_ends(X, Y, START)
    np.testing.assert_allclose(X @ end, Y)
    other = shortest(X, Y)
    assert np.linalg.norm(end - START) < np.linalg.norm(other - START)
    # The way from the start is a mix of the rows
    np.testing.assert_allclose(shortest(X, X @ (end - START)), end - START, atol=1e-10)


def test_a_start_that_is_a_solution_stays():
    w = shortest(X, Y) + 0.0
    np.testing.assert_allclose(where_it_ends(X, Y, w), w)
    np.testing.assert_allclose(descend(X, Y, w, 0.05, 100), w)


def test_many_features_need_no_large_matrix():
    wide, y = rng.normal(size=(20, 200_000)), rng.normal(size=20)
    np.testing.assert_allclose(wide @ shortest(wide, y), y, atol=1e-9)


def test_the_start_is_not_changed():
    start = np.ones(8)
    descend(X, Y, start, 0.05, 3)
    np.testing.assert_array_equal(start, np.ones(8))
