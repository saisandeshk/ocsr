import numpy as np

from _load import load_solution

softmax_last_axis = load_solution(__file__).softmax_last_axis


def test_one_row_of_three_scores():
    result = softmax_last_axis(np.array([[1.0, 2.0, 3.0]]))
    assert np.allclose(result, [[0.09003057, 0.24472847, 0.66524096]])


def test_equal_scores_share_the_weight():
    assert np.allclose(softmax_last_axis(np.ones((2, 5))), np.full((2, 5), 0.2))


def test_a_single_axis():
    assert np.allclose(softmax_last_axis(np.array([0.0, np.log(3.0)])), [0.25, 0.75])


def test_each_row_is_on_its_own():
    Z = np.array([[0.0, 0.0], [0.0, np.log(3.0)]])
    assert np.allclose(softmax_last_axis(Z), [[0.5, 0.5], [0.25, 0.75]])


def test_a_batch_with_heads_keeps_its_shape():
    Z = np.random.default_rng(0).normal(size=(2, 3, 4, 6))
    result = softmax_last_axis(Z)
    assert result.shape == (2, 3, 4, 6)
    assert np.allclose(result.sum(axis=-1), np.ones((2, 3, 4)))


def test_every_row_of_a_batch_is_the_softmax_of_that_row():
    Z = np.random.default_rng(1).normal(size=(2, 3, 4, 6))
    row = np.exp(Z[1, 2, 3]) / np.exp(Z[1, 2, 3]).sum()
    assert np.allclose(softmax_last_axis(Z)[1, 2, 3], row)


def test_large_scores_do_not_overflow():
    with np.errstate(over="raise", invalid="raise"):
        result = softmax_last_axis(np.array([[1000.0, 1000.0], [-1000.0, 0.0]]))
    assert np.allclose(result, [[0.5, 0.5], [0.0, 1.0]])


def test_a_hidden_position_gets_no_weight():
    result = softmax_last_axis(np.array([[0.0, -np.inf, 0.0]]))
    assert np.allclose(result, [[0.5, 0.0, 0.5]])


def test_the_scores_stay_as_they_were():
    Z = np.array([[1.0, 2.0, 3.0]])
    softmax_last_axis(Z)
    assert np.array_equal(Z, [[1.0, 2.0, 3.0]])
