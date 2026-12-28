import numpy as np

from _load import load_solution

mod = load_solution(__file__)
collect, output_error = mod.collect, mod.output_error


def test_a_single_row_by_hand():
    assert np.allclose(collect([np.array([[1.0, 3.0]])]), [[1, 3], [3, 9]])


def test_batches_count_by_their_rows():
    X = np.random.default_rng(0).normal(size=(30, 4))
    want = sum(np.outer(x, x) for x in X) / 30
    assert np.allclose(collect([X]), want) and np.allclose(
        collect([X[:1], X[1:8], X[8:]]), want
    )


def test_the_batches_are_read_once_and_one_at_a_time():
    X = np.random.default_rng(1).normal(size=(12, 3))
    got = collect(X[i : i + 5] for i in range(0, 12, 5))
    assert np.allclose(got, X.T @ X / 12)


def test_the_error_is_that_of_the_outputs():
    rng = np.random.default_rng(2)
    X, W, W2 = (
        rng.normal(size=(200, 6)),
        rng.normal(size=(4, 6)),
        rng.normal(size=(4, 6)),
    )
    want = np.mean((X @ W2.T - X @ W.T) ** 2, axis=0)
    got = output_error(W, W2, collect([X]))
    assert got.shape == (4,) and np.allclose(got, want)


def test_equal_weights_have_no_error():
    W = np.ones((2, 3))
    assert np.allclose(output_error(W, W.copy(), np.eye(3)), 0)


def test_an_input_that_is_always_zero_forgives_everything():
    X = np.random.default_rng(3).normal(size=(50, 3)) * [1, 0, 1]
    got = output_error(
        np.array([[1.0, 2.0, 3.0]]), np.array([[1.0, -99.0, 3.0]]), collect([X])
    )
    assert np.allclose(got, 0)


def test_errors_can_make_up_for_each_other():
    # The two inputs are always equal, so +0.1 and -0.1 cancel.
    x = np.random.default_rng(4).normal(size=(50, 1))
    H = collect([np.hstack([x, x])])
    W = np.array([[1.0, 1.0]])
    assert (
        output_error(W, W + [0.1, -0.1], H)[0]
        < 1e-12
        < output_error(W, W + [0.1, 0.1], H)[0]
    )


def test_nothing_that_was_passed_in_is_changed():
    X, W = np.ones((3, 2)), np.zeros((1, 2))
    H = collect([X])
    before = H.copy()
    output_error(W, W + 1, H)
    assert (
        np.array_equal(X, np.ones((3, 2))) and np.array_equal(H, before) and not W.any()
    )
