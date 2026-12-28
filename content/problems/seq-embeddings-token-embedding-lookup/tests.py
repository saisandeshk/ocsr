import numpy as np
import pytest
from _load import load_solution

embedding_forward = load_solution(__file__).embedding_forward

TABLE = np.array([[0.0, 0.1], [1.0, 1.1], [2.0, 2.1]])


def test_a_row_for_each_token():
    assert embedding_forward(np.array([2, 0]), TABLE).tolist() == [
        [2.0, 2.1],
        [0.0, 0.1],
    ]


def test_the_same_token_has_the_same_numbers():
    got = embedding_forward(np.array([1, 1, 1]), TABLE)
    assert (got == TABLE[1]).all()


def test_a_batch_of_sentences():
    ids = np.array([[0, 1, 2, 2], [1, 1, 0, 0]])
    got = embedding_forward(ids, TABLE)
    assert (
        got.shape == (2, 4, 2)
        and got[0, 3].tolist() == [2.0, 2.1]
        and got[1, 2].tolist() == [0.0, 0.1]
    )


def test_other_shapes_of_tokens_work():
    assert embedding_forward(np.array(1), TABLE).tolist() == [1.0, 1.1]
    assert embedding_forward(np.zeros((2, 3, 4), dtype=int), TABLE).shape == (
        2,
        3,
        4,
        2,
    )
    assert embedding_forward(np.zeros((0,), dtype=int), TABLE).shape == (0, 2)


def test_it_is_a_product_with_one_hot_rows():
    rng = np.random.default_rng(0)
    table, ids = rng.normal(size=(7, 5)), rng.integers(0, 7, size=20)
    assert np.allclose(embedding_forward(ids, table), np.eye(7)[ids] @ table)


def test_a_number_that_no_token_has():
    for wrong in ([3], [0, 99], [-1], [[0, 1], [2, -3]]):
        with pytest.raises(IndexError):
            embedding_forward(np.array(wrong), TABLE)


def test_a_change_in_the_result_does_not_reach_the_table():
    table = TABLE.copy()
    embedding_forward(np.array([0, 1]), table)[:] = 99
    assert np.array_equal(table, TABLE)
