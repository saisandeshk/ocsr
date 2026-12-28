import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
tanh_forward, tanh_backward = _module.tanh_forward, _module.tanh_backward


def test_three_values_by_hand():
    # exp(log 2) = 2, so the fraction is (2 - 1/2) / (2 + 1/2) = 3/5.
    x = np.array([-np.log(2), 0.0, np.log(2)])
    assert np.allclose(tanh_forward(x), [-0.6, 0, 0.6])


def test_the_slope_from_the_output():
    # 1 - 0.6 squared is 0.64.
    got = tanh_backward(np.array([1.0, 2.0, -10.0]), np.array([-0.6, 0.0, 0.6]))
    assert np.allclose(got, [0.64, 2, -6.4])


def test_a_batch_keeps_its_shape():
    x = np.random.default_rng(0).normal(size=(2, 3, 4))
    assert np.allclose(tanh_forward(x), np.tanh(x))
    assert tanh_forward(x).shape == (2, 3, 4)


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-5
    slope = (tanh_forward(x + h) - tanh_forward(x - h)) / (2 * h)
    assert np.allclose(
        tanh_backward(grad_output, tanh_forward(x)), grad_output * slope, atol=1e-8
    )


def test_large_inputs_do_not_overflow():
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(
            tanh_forward(np.array([-1000.0, -30.0, 30.0, 1000.0])), [-1, -1, 1, 1]
        )
        assert np.allclose(
            tanh_forward(np.array([-100, 100], dtype=np.float32)), [-1, 1]
        )


def test_tiny_inputs_keep_their_digits():
    x = np.array([1e-12, -3e-9, 2e-5])
    # Compared by their ratio: the difference to 0 would look fine for any small number.
    assert np.allclose(tanh_forward(x) / np.tanh(x), 1, rtol=1e-13, atol=0)


def test_zero_stays_zero():
    assert tanh_forward(np.array([0.0]))[0] == 0


def test_the_arrays_stay_as_they_were():
    x = np.array([-1.0, 1.0])
    tanh_forward(x)
    tanh_backward(x, x)
    assert np.array_equal(x, [-1, 1])


def test_it_is_written_with_exponentials():
    nodes = ast.walk(ast.parse(Path(_module.__file__).read_text()))
    used = {n.attr for n in nodes if isinstance(n, ast.Attribute)} & {
        "tanh",
        "sinh",
        "cosh",
    }
    assert not used, f"write it without {' and '.join(sorted(used))}"
