import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
should_run_in_fp16, autocast_dtype_for = (
    _module.should_run_in_fp16,
    _module.autocast_dtype_for,
)
autocast = _module.autocast


def _types(*inputs):
    """An operation that only says what it was given."""
    return [str(x.dtype) for x in inputs]


def test_products_run_with_16_bits():
    for name in ("matmul", "linear", "conv2d", "relu"):
        assert should_run_in_fp16(name) is True
        assert autocast_dtype_for(name) == "float16"


def test_sums_and_exponentials_run_with_32_bits():
    for name in (
        "softmax",
        "log_softmax",
        "layer_norm",
        "batch_norm",
        "cross_entropy",
        "sum",
        "mean",
        "exp",
        "log",
    ):
        assert should_run_in_fp16(name) is False
        assert autocast_dtype_for(name) == "float32"


def test_an_unknown_operation_is_an_error():
    x = np.ones(2, dtype=np.float32)
    for call in (
        should_run_in_fp16,
        autocast_dtype_for,
        lambda name: autocast(name, _types, x),
    ):
        with pytest.raises(ValueError, match="fft"):
            call("fft")


def test_the_inputs_are_cast_in_both_directions():
    half, single = np.ones(2, dtype=np.float16), np.ones(2, dtype=np.float32)
    assert autocast("matmul", _types, half, single) == ["float16", "float16"]
    assert autocast("softmax", _types, half) == ["float32"]
    assert autocast("sum", _types, single, half, single) == ["float32"] * 3


def test_whole_numbers_and_masks_are_left_alone():
    scores, targets, mask = (
        np.ones((1, 2), np.float16),
        np.array([50_001]),
        np.array([True]),
    )
    assert autocast("cross_entropy", _types, scores, targets, mask) == [
        "float32",
        "int64",
        "bool",
    ]
    assert autocast("matmul", _types, targets) == ["int64"]


def test_a_sum_that_float16_cannot_hold():
    x = np.full(1000, 100.0, dtype=np.float16)
    assert autocast("sum", np.sum, x) == 100_000


def test_the_result_of_the_operation_comes_back():
    a, b = np.array([[1.0, 2], [3, 4]], np.float32), np.array([[1.0], [10]], np.float32)
    got = autocast("matmul", np.matmul, a, b)
    assert got.dtype == np.float16
    assert np.array_equal(got, [[21], [43]])


def test_the_inputs_stay_as_they_were():
    x = np.array([0.1, 0.2], dtype=np.float32)
    before = x.copy()
    autocast("relu", lambda a: np.maximum(a, 0, out=a), x)
    assert x.dtype == np.float32 and np.array_equal(x, before)
