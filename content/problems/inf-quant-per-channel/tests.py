import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
quantize_rows = _module.quantize_rows
multiply = _module.multiply


def test_two_rows_by_hand():
    Q, scales = quantize_rows(np.array([[127.0, -2.0, 0.4], [0.0, 0.0126, -0.0254]]))
    assert Q.tolist() == [[127, -2, 0], [0, 63, -127]]
    assert (
        Q.dtype == np.int8 and np.allclose(scales, [1, 0.0002]) and scales.shape == (2,)
    )


def test_each_row_uses_its_whole_range():
    rng = np.random.default_rng(0)
    for M, N in ((3, 8), (5, 5), (6, 2)):
        W = rng.normal(size=(M, N)) * 10.0 ** np.arange(-3, M - 3)[:, None]
        Q, scales = quantize_rows(W)
        assert Q.shape == (M, N) and (np.abs(Q).max(axis=1) == 127).all()
        assert (
            np.abs(Q * scales[:, None] - W) <= scales[:, None] / 2 * (1 + 1e-9)
        ).all(), (M, N)


def test_a_row_of_zeros():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        Q, scales = quantize_rows(np.array([[0.0, 0.0], [1.0, -1.0]]))
    assert Q.tolist() == [[0, 0], [127, -127]] and scales[0] == 1


def test_a_product_of_whole_numbers_by_hand():
    Q, q = np.array([[1, 2], [-3, 4]], dtype=np.int8), np.array([5, 6], dtype=np.int8)
    got = multiply(Q, np.array([0.5, 0.1]), q, 2.0)
    assert np.allclose(got, [17, 1.8])


def test_large_sums_do_not_wrap_around():
    Q, q = np.full((2, 5000), 127, dtype=np.int8), np.full(5000, 127, dtype=np.int8)
    Q[1] = -127
    assert np.allclose(
        multiply(Q, np.ones(2), q, 1.0), [5000 * 127**2, -5000 * 127**2], rtol=1e-12
    )


def test_the_result_is_close_to_the_true_product():
    rng = np.random.default_rng(1)
    W = rng.normal(size=(6, 300)) * np.array(
        [[100.0], [1.0], [0.01], [5.0], [0.3], [20.0]]
    )
    x = rng.normal(size=300)
    q, scale = quantize_rows(x[None, :])
    got = multiply(*quantize_rows(W), q[0], scale[0])
    assert got.shape == (6,)
    assert (
        np.abs(got - W @ x) < 0.02 * np.linalg.norm(W, axis=1) * np.linalg.norm(x)
    ).all()


def test_nothing_is_changed():
    W, q = np.array([[1.0, 2.0]]), np.array([3, 4], dtype=np.int8)
    Q, scales = quantize_rows(W)
    before = Q.copy(), scales.copy()
    multiply(Q, scales, q, 0.5)
    assert W.tolist() == [[1, 2]] and q.tolist() == [3, 4]
    assert np.array_equal(Q, before[0]) and np.array_equal(scales, before[1])
