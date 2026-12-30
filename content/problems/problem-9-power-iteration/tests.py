import numpy as np

from _load import load_solution

power_iteration = load_solution(__file__).power_iteration


def symmetric(values, seed=0):
    """A matrix with these eigenvalues, and its eigenvectors as columns."""
    n = len(values)
    Q = np.linalg.qr(np.random.default_rng(seed).normal(size=(n, n)))[0]
    return Q @ np.diag(values) @ Q.T, Q


def test_two_by_two_by_hand():
    value, v, _ = power_iteration(
        np.array([[2.0, 1.0], [1.0, 2.0]]), np.array([1.0, 0.0])
    )
    assert np.isclose(value, 3) and np.allclose(v, [0.5**0.5, 0.5**0.5])


def test_a_single_step_by_hand():
    # (1, 0) goes to (3, 4), which has length 5.
    value, v, steps = power_iteration(
        np.array([[3.0, 0.0], [4.0, 1.0]]), np.array([2.0, 0.0]), limit=1
    )
    assert steps == 1 and np.allclose(v, [0.6, 0.8])
    assert np.isclose(value, 0.6 * 1.8 + 0.8 * (2.4 + 0.8))


def test_a_start_that_is_right_takes_one_step():
    A = np.diag([5.0, 1.0])
    value, v, steps = power_iteration(A, np.array([-7.0, 0.0]))
    assert steps == 1 and np.isclose(value, 5) and np.allclose(v, [-1, 0])
    # A change of 0 is not more than a tolerance of 0.
    assert power_iteration(A, np.array([1.0, 0.0]), tolerance=0.0)[2] == 1


def test_the_largest_one_of_many():
    A, Q = symmetric([4.0, 2.5, -3.0, 0.1, 1.0], seed=1)
    value, v, _ = power_iteration(A, np.ones(5))
    assert (
        np.isclose(value, 4)
        and np.isclose(abs(v @ Q[:, 0]), 1)
        and np.isclose(np.linalg.norm(v), 1)
    )


def test_a_matrix_that_is_not_symmetric():
    A = np.array([[0.9, 0.2], [0.1, 0.8]])
    value, v, _ = power_iteration(A, np.array([1.0, 5.0]))
    assert np.isclose(value, 1) and np.allclose(v / v.sum(), [2 / 3, 1 / 3])


def test_large_and_small_matrices_do_not_overflow():
    for scale in (1e-6, 1e6):
        value, v, _ = power_iteration(
            scale * np.array([[2.0, 1.0], [1.0, 2.0]]), np.array([1.0, 0.2])
        )
        assert np.isclose(value, 3 * scale, atol=0) and np.isfinite(v).all()


def test_the_steps_follow_the_quotient_of_the_two_largest():
    # The part along the second axis is t = 1, 1/2, 1/4, ... of the first,
    # and both are scaled.
    counted = [
        power_iteration(np.diag([1.0, q]), np.array([1.0, 1.0]), 1e-6)[2]
        for q in (0.1, 0.5, 0.9)
    ]
    want = []
    for q in (0.1, 0.5, 0.9):
        track = np.array([[1.0, q**n] for n in range(400)])
        track /= np.linalg.norm(track, axis=1, keepdims=True)
        want.append(
            1 + int(np.argmax(np.abs(np.diff(track, axis=0)).max(axis=1) <= 1e-6))
        )
    assert counted == want


def test_the_limit_ends_what_would_go_on():
    A = np.diag([1.0, 0.999999])
    _, v, steps = power_iteration(A, np.array([1.0, 1.0]), tolerance=0.0, limit=50)
    assert steps == 50 and np.allclose(v, [0.5**0.5, 0.5**0.5], atol=1e-4)


def test_nothing_that_was_passed_in_is_changed():
    A, v = np.array([[2, 1], [1, 2]]), np.array([1, 0])
    power_iteration(A, v)
    assert A.tolist() == [[2, 1], [1, 2]] and v.tolist() == [1, 0]
