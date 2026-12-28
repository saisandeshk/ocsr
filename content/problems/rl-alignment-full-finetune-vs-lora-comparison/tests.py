import numpy as np
from solution import merged, mixed_batch, rows_to_merge

rng = np.random.default_rng(0)
K, R, IN, OUT = 4, 2, 7, 5
W, A, B = (
    rng.normal(size=(OUT, IN)),
    rng.normal(size=(K, R, IN)),
    rng.normal(size=(K, OUT, R)),
)
SCALE = np.array([1.0, 0.5, -2.0, 3.0])


def test_one_adapter_for_all_is_the_ordinary_layer():
    x = rng.normal(size=(3, IN))
    want = x @ W.T + 0.5 * x @ A[1].T @ B[1].T
    np.testing.assert_allclose(
        mixed_batch(x, np.array([1, 1, 1]), W, A, B, SCALE), want
    )


def test_every_row_gets_its_own_adapter():
    x, which = rng.normal(size=(9, IN)), np.array([3, 0, 2, 2, 1, 0, 3, 3, 1])
    y = mixed_batch(x, which, W, A, B, SCALE)
    for i, k in enumerate(which):
        np.testing.assert_allclose(y[i], W @ x[i] + SCALE[k] * B[k] @ (A[k] @ x[i]))


def test_a_row_without_an_adapter_gets_the_plain_model():
    x = rng.normal(size=(3, IN))
    y = mixed_batch(x, np.array([-1, 3, -1]), W, A, B, SCALE)
    np.testing.assert_allclose(y[[0, 2]], x[[0, 2]] @ W.T)
    assert np.abs(y[1] - W @ x[1]).max() > 1e-3


def test_the_merged_matrix_does_the_same():
    x = rng.normal(size=(6, IN))
    for k in range(K):
        np.testing.assert_allclose(
            x @ merged(k, W, A, B, SCALE).T,
            mixed_batch(x, np.full(6, k), W, A, B, SCALE),
        )


def test_merging_pays_off_after_enough_rows():
    # 10 * 30 / 40 = 7.5 rows, for any rank
    for rank in (1, 4, 16):
        assert [rows_to_merge((10, 30), rank, n) for n in (0, 7, 8, 100)] == [
            False,
            False,
            True,
            True,
        ]


def test_equal_costs_do_not_count_as_fewer():
    # 4 * 4 / 8 = 2 rows
    assert not rows_to_merge((4, 4), 3, 2)
    assert rows_to_merge((4, 4), 3, 3)


def test_nothing_that_is_passed_in_changes():
    x, which = rng.normal(size=(2, IN)), np.array([-1, 0])
    before = [a.copy() for a in (x, which, W, A, B, SCALE)]
    mixed_batch(x, which, W, A, B, SCALE)
    merged(0, W, A, B, SCALE)
    for now, then in zip((x, which, W, A, B, SCALE), before):
        np.testing.assert_array_equal(now, then)
