import numpy as np

from _load import load_solution

gram_schmidt = load_solution(__file__).gram_schmidt


def some(K, D, seed=0):
    return np.random.default_rng(seed).normal(size=(K, D))


def test_two_vectors_in_the_plane():
    # Of (2, 1), the shadow on the first axis is (2, 0).
    assert np.allclose(
        gram_schmidt(np.array([[5.0, 0.0], [2.0, 1.0]])), [[1, 0], [0, 1]]
    )


def test_a_single_vector_gets_length_one():
    assert np.allclose(gram_schmidt(np.array([[3.0, 0.0, -4.0]])), [[0.6, 0, -0.8]])


def test_all_axes_have_length_one_and_right_angles():
    for K, D in ((2, 3), (4, 4), (5, 9)):
        Q = gram_schmidt(some(K, D, seed=K))
        assert Q.shape == (K, D) and np.allclose(Q @ Q.T, np.eye(K)), (K, D)


def test_the_first_vectors_are_mixtures_of_the_first_axes():
    V = some(4, 6, seed=1)
    Q = gram_schmidt(V)
    for k in range(1, 5):
        assert np.allclose(V[:k] @ Q[:k].T @ Q[:k], V[:k]), k


def test_each_axis_points_with_its_vector():
    V = some(5, 5, seed=2)
    assert (np.sum(gram_schmidt(V) * V, axis=1) > 0).all()


def test_axes_stay_as_they_are():
    Q = gram_schmidt(some(3, 4, seed=3))
    assert np.allclose(gram_schmidt(Q), Q)
    assert np.allclose(gram_schmidt(-Q), -Q)


def test_vectors_that_nearly_point_the_same_way():
    e = 1e-8
    Q = gram_schmidt(np.array([[1, e, 0, 0], [1, 0, e, 0], [1, 0, 0, e]]))
    assert np.abs(Q @ Q.T - np.eye(3)).max() < 1e-6


def test_whole_numbers_and_unchanged_vectors():
    V = np.array([[1, 1], [0, 2]])
    r = 0.5**0.5
    assert np.allclose(gram_schmidt(V), [[r, r], [-r, r]])
    assert V.tolist() == [[1, 1], [0, 2]]
