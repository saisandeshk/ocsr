import numpy as np

from _load import load_solution

_module = load_solution(__file__)
eigen_pairs = _module.eigen_pairs
after = _module.after


def some(seed):
    """A matrix with two different real eigenvalues, made from them."""
    rng = np.random.default_rng(seed)
    values = np.array([1.1, -0.6]) * rng.uniform(0.8, 1.2, size=2)
    V = np.array([[1.0, 0.4], [-0.3, 1.0]]) + rng.uniform(-0.2, 0.2, size=(2, 2))
    return V @ np.diag(values) @ np.linalg.inv(V)


def test_a_symmetric_matrix_by_hand():
    (one, v), (two, w) = eigen_pairs(np.array([[2.0, 1.0], [1.0, 2.0]]))
    r = 0.5**0.5
    assert np.isclose(one, 3) and np.isclose(two, 1)
    assert np.allclose(v, [r, r]) and np.allclose(w, [r, -r])


def test_a_diagonal_matrix_stretches_along_the_axes():
    for A, first, second in (
        (np.diag([5.0, 2.0]), [1, 0], [0, 1]),
        (np.diag([-4.0, 3.0]), [0, 1], [1, 0]),
    ):
        (one, v), (two, w) = eigen_pairs(A)
        assert one == max(np.diag(A)) and two == min(np.diag(A))
        assert np.allclose(v, first) and np.allclose(w, second)


def test_a_triangle_has_a_row_of_zeros():
    for A in (np.array([[2.0, 5.0], [0.0, 3.0]]), np.array([[3.0, 0.0], [5.0, 2.0]])):
        for value, vector in eigen_pairs(A):
            assert np.allclose(A @ vector, value * vector) and np.isclose(
                np.linalg.norm(vector), 1
            )


def test_every_pair_does_what_it_says():
    for seed in range(30):
        A = some(seed)
        pairs = eigen_pairs(A)
        assert len(pairs) == 2 and pairs[0][0] > pairs[1][0]
        for value, vector in pairs:
            assert np.allclose(A @ vector, value * vector), seed
            assert (
                np.isclose(np.linalg.norm(vector), 1)
                and vector[np.abs(vector).argmax()] > 0
            )


def test_the_values_add_up_to_the_trace():
    A = some(99)
    (one, _), (two, _) = eigen_pairs(A)
    assert np.isclose(one + two, np.trace(A)) and np.isclose(
        one * two, np.linalg.det(A)
    )


def test_steps_agree_with_multiplying_again_and_again():
    for seed in range(10):
        A, x = some(seed), np.array([2.0, -1.0])
        want = x
        for steps in range(8):
            assert np.allclose(after(A, x, steps), want), (seed, steps)
            want = A @ want


def test_the_start_is_forgotten():
    A = np.array([[0.9, 0.2], [0.1, 0.8]])
    for start in ([300.0, 0.0], [0.0, 300.0], [100.0, 200.0]):
        assert np.allclose(after(A, np.array(start), 1000), [200, 100])


def test_whole_numbers_and_unchanged_inputs():
    A, x = np.array([[0, 1], [1, 1]]), np.array([0, 1])
    # The Fibonacci numbers.
    assert np.allclose(after(A, x, 10), [55, 89])
    assert A.tolist() == [[0, 1], [1, 1]] and x.tolist() == [0, 1]
