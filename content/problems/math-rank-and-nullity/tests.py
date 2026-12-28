import numpy as np

from _load import load_solution

new_columns = load_solution(__file__).new_columns


def test_two_columns_that_differ():
    assert new_columns(np.array([[1.0, 0.0], [2.0, 5.0]])) == [0, 1]


def test_a_multiple_and_a_sum_are_not_new():
    a, b = np.array([1.0, 2.0, 4.0]), np.array([0.0, 3.0, -1.0])
    assert new_columns(np.column_stack([a, 3 * a, b, a + b])) == [0, 2]


def test_a_later_column_can_be_new_again():
    a, b, c = np.eye(3)
    assert new_columns(np.column_stack([a, a, b, a - b, c])) == [0, 2, 4]


def test_zeros_say_nothing():
    A = np.array([[0.0, 0.0, 2.0], [0.0, 1.0, 1.0]])
    assert new_columns(A) == [1, 2]
    assert new_columns(np.zeros((3, 2))) == []


def test_no_more_new_ones_than_there_are_rows():
    assert new_columns(np.array([[1.0, 2.0, 3.0]])) == [0]
    A = np.random.default_rng(0).normal(size=(3, 6))
    assert new_columns(A) == [0, 1, 2]


def test_a_zero_at_the_top_is_no_reason_to_stop():
    assert new_columns(np.array([[0.0, 1.0], [1.0, 0.0], [0.0, 0.0]])) == [0, 1]


def test_agrees_with_the_rank_of_the_first_columns():
    rng = np.random.default_rng(1)
    for _ in range(40):
        M, N = rng.integers(1, 7, size=2)
        A = rng.integers(-1, 2, size=(M, N)) @ np.diag(rng.integers(0, 3, size=N))
        ranks = [0] + [int(np.linalg.matrix_rank(A[:, : j + 1])) for j in range(N)]
        assert new_columns(A) == [j for j in range(N) if ranks[j + 1] > ranks[j]], (
            A.tolist()
        )


def test_rounding_is_not_taken_for_something_new():
    rng = np.random.default_rng(2)
    a, b = rng.normal(size=(2, 8))
    assert new_columns(np.column_stack([a, b, a / 3 + b / 7, 0.1 * a - 0.3 * b])) == [
        0,
        1,
    ]


def test_plain_numbers_and_an_unchanged_table():
    A = np.array([[1, 2], [3, 4]])
    got = new_columns(A)
    assert (
        got == [0, 1]
        and all(type(j) is int for j in got)
        and A.tolist() == [[1, 2], [3, 4]]
    )
