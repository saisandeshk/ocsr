import numpy as np

from _load import load_solution

top_k = load_solution(__file__).top_k


def test_the_best_of_each_row():
    indexes, values = top_k(np.array([[1.0, 9.0, 5.0], [7.0, 2.0, 3.0]]), 2)
    assert indexes.tolist() == [[1, 2], [0, 2]] and values.tolist() == [[9, 5], [7, 3]]


def test_of_equal_scores_the_lower_index_first():
    indexes, values = top_k(np.array([[0.1, 2.0, 0.3, 2.0, 2.0]]), 3)
    assert indexes.tolist() == [[1, 3, 4]] and values.tolist() == [[2, 2, 2]]
    assert top_k(np.zeros((2, 6)), 4)[0].tolist() == [[0, 1, 2, 3]] * 2


def test_only_the_best_one():
    indexes, values = top_k(np.array([[1.0, 3.0], [4.0, 2.0]]), 1)
    assert indexes.shape == values.shape == (2, 1) and indexes[:, 0].tolist() == [1, 0]


def test_all_of_them_is_a_full_sorting():
    scores = np.random.default_rng(0).normal(size=(3, 5))
    _, values = top_k(scores, 5)
    assert np.allclose(values, np.sort(scores, axis=1)[:, ::-1])


def test_as_many_rows_as_columns():
    scores = np.array([[1.0, 2.0, 3.0], [6.0, 5.0, 4.0], [8.0, 9.0, 7.0]])
    indexes, values = top_k(scores, 3)
    assert indexes.tolist() == [
        [2, 1, 0],
        [0, 1, 2],
        [1, 0, 2],
    ] and values.tolist() == [[3, 2, 1], [6, 5, 4], [9, 8, 7]]


def test_scores_below_0():
    assert top_k(np.array([[-5.0, -1.0, -3.0]]), 2)[1].tolist() == [[-1, -3]]


def test_the_values_stand_at_the_indexes():
    scores = np.random.default_rng(1).integers(0, 9, size=(6, 30)) / 2
    indexes, values = top_k(scores, 7)
    for b in range(6):
        want = sorted(range(30), key=lambda v: (-scores[b, v], v))[:7]
        assert (
            indexes[b].tolist() == want
            and values[b].tolist() == scores[b, want].tolist()
        )


def test_the_scores_are_left_as_they_were():
    scores = np.array([[3.0, 1.0, 2.0]])
    top_k(scores, 2)[1][:] = 0
    assert scores.tolist() == [[3.0, 1.0, 2.0]]
