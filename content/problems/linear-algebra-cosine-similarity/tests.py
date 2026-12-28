import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
cosine_to_all = _module.cosine_to_all
most_similar = _module.most_similar


def test_same_opposite_and_right_angle():
    rows = np.array([[2.0, 0.0], [-5.0, 0.0], [0.0, 3.0], [1.0, 1.0]])
    assert np.allclose(
        cosine_to_all(np.array([7.0, 0.0]), rows), [1, -1, 0, np.sqrt(0.5)]
    )


def test_the_length_plays_no_part():
    rng = np.random.default_rng(0)
    q, rows = rng.normal(size=4), rng.normal(size=(6, 4))
    stretched = rows * np.array([[0.01], [1], [5], [100], [3], [1e6]])
    assert np.allclose(cosine_to_all(q, rows), cosine_to_all(9 * q, stretched))


def test_agrees_with_one_pair_at_a_time():
    rng = np.random.default_rng(1)
    q, rows = rng.normal(size=3), rng.normal(size=(5, 3))
    want = [sum(q * r) / (sum(q * q) * sum(r * r)) ** 0.5 for r in rows]
    got = cosine_to_all(q, rows)
    assert got.shape == (5,) and np.allclose(got, want)


def test_a_vector_of_zeros_is_similar_to_nothing():
    rows = np.array([[0.0, 0.0], [1.0, 2.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert np.allclose(cosine_to_all(np.array([1.0, 2.0]), rows), [0, 1])
        assert np.allclose(cosine_to_all(np.zeros(2), rows), [0, 0])


def test_rounding_does_not_lead_out_of_the_range():
    rows = np.random.default_rng(2).normal(size=(500, 7))
    for sign in (1, -1):
        for q in rows[:100]:
            got = cosine_to_all(sign * q, rows)
            assert got.min() >= -1 and got.max() <= 1


def test_the_best_ones_in_their_order():
    rows = np.array([[1.0, 5.0], [1.0, 0.1], [-1.0, 0.0], [1.0, 1.0], [90.0, 95.0]])
    assert most_similar(np.array([1.0, 0.0]), rows, 3).tolist() == [1, 3, 4]
    assert most_similar(np.array([1.0, 0.0]), rows, 5).tolist() == [1, 3, 4, 0, 2]


def test_equal_ones_keep_their_order():
    rows = np.zeros((40, 2))
    rows[17] = [0.0, 3.0]
    assert most_similar(np.array([0.0, 1.0]), rows, 5).tolist() == [17, 0, 1, 2, 3]


def test_nothing_that_was_passed_in_is_changed():
    q, rows = np.array([3.0, 4.0]), np.array([[3.0, 4.0], [0.0, 2.0]])
    most_similar(q, rows, 1)
    assert q.tolist() == [3, 4] and rows.tolist() == [[3, 4], [0, 2]]
