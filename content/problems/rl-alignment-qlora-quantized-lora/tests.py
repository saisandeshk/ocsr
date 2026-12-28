import numpy as np

from _load import load_solution

_module = load_solution(__file__)
compute_int8_scale, quantize_int8 = _module.compute_int8_scale, _module.quantize_int8
dequantize_int8, qlora_linear_forward = (
    _module.dequantize_int8,
    _module.qlora_linear_forward,
)


def test_the_largest_number_becomes_127():
    W = np.array([[1.0, -25.4], [5.0, 0.0]])
    scale = compute_int8_scale(W)
    assert isinstance(scale, float) and np.isclose(scale, 0.2)
    q = quantize_int8(W, scale)
    assert q.dtype == np.int8
    assert q.tolist() == [[5, -127], [25, 0]]


def test_a_scale_for_each_row():
    W = np.array([[127.0, 1, 2], [-0.254, 0.1, 0]])
    scale = compute_int8_scale(W, per_row=True)
    assert np.allclose(scale, [[1], [0.002]])
    assert quantize_int8(W, scale).tolist() == [[127, 1, 2], [-127, 50, 0]]


def test_the_nearest_number_and_not_the_next_lower():
    assert quantize_int8(np.array([0.9, -0.9, 2.2, -2.2]), 1.0).tolist() == [
        1,
        -1,
        2,
        -2,
    ]


def test_beyond_the_grid_is_cut_off():
    assert quantize_int8(np.array([130.0, 500, -130, -500]), 1.0).tolist() == [
        127,
        127,
        -128,
        -128,
    ]


def test_zeros_do_no_harm():
    with np.errstate(all="raise"):
        assert compute_int8_scale(np.zeros((2, 3))) == 1
        assert np.allclose(
            compute_int8_scale(np.array([[0.0, 0], [254, 1]]), per_row=True), [[1], [2]]
        )


def test_back_to_ordinary_numbers():
    got = dequantize_int8(np.array([[100, -128], [3, 0]], dtype=np.int8), 2.0)
    assert got.dtype == np.float32
    assert np.array_equal(got, [[200, -256], [6, 0]])
    got = dequantize_int8(
        np.array([[100, -128], [3, 0]], dtype=np.int8), np.array([[2.0], [0.5]])
    )
    assert got.dtype == np.float32
    assert np.array_equal(got, [[200, -256], [1.5, 0]])


def test_the_error_is_half_a_step_at_most():
    W = np.random.default_rng(0).normal(size=(20, 30))
    W[3, 4] = 50
    for per_row in (False, True):
        scale = compute_int8_scale(W, per_row)
        error = np.abs(dequantize_int8(quantize_int8(W, scale), scale) - W)
        assert np.all(error <= np.asarray(scale) / 2 * 1.001)
    # With a scale for each row, the outlier only spoils its own.
    assert np.delete(error, 3, axis=0).max() < 0.02 < error[3].max()


def test_the_layer_is_the_rounded_matrix_plus_the_adapter():
    rng = np.random.default_rng(1)
    x, W, A, B = (rng.normal(size=s) for s in ((5, 4), (3, 4), (2, 4), (3, 2)))
    for per_row in (False, True):
        scale = compute_int8_scale(W, per_row)
        q = quantize_int8(W, scale)
        got = qlora_linear_forward(x, q, scale, A, B, 6, 2)
        assert got.shape == (5, 3)
        assert np.allclose(got, x @ (scale * q.astype(float) + 3 * B @ A).T, atol=1e-5)
        assert np.allclose(got, x @ (W + 3 * B @ A).T, atol=0.1)


def test_the_arrays_stay_as_they_were():
    W = np.random.default_rng(2).normal(size=(3, 4))
    before = W.copy()
    q = quantize_int8(W, compute_int8_scale(W, per_row=True))
    stored = q.copy()
    dequantize_int8(q, 0.1)
    assert np.array_equal(W, before) and np.array_equal(q, stored)
