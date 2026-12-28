import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
softplus = _module.softplus


def test_values_by_hand():
    # 1 + exp(x) is 2, 4 and 4/3 for these.
    x = np.array([0.0, np.log(3), -np.log(3)])
    assert np.allclose(softplus(x), [np.log(2), np.log(4), np.log(4 / 3)], rtol=1e-12)


def test_large_inputs_come_out_unchanged():
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(
            softplus(np.array([50.0, 1000.0, 1e6])), [50, 1000, 1e6], rtol=1e-12
        )


def test_small_results_keep_their_digits():
    # For a tiny u, log(1 + u) = u - u^2 / 2, so softplus(x) is exp(x) to nine
    # digits and more.
    x = np.array([-25.0, -40.0, -200.0])
    assert np.allclose(softplus(x), np.exp(x), rtol=1e-10, atol=0)


def test_at_ten_and_twenty_the_rest_is_not_dropped():
    # softplus(x) - x = log(1 + exp(-x)), which is 4.5398899e-05 at 10
    # and 2.0611536e-09 at 20.
    x = np.array([10.0, 20.0])
    assert np.allclose(
        softplus(x) - x,
        [4.5398899216870535e-05, 2.0611536181902037e-09],
        rtol=1e-5,
        atol=0,
    )


def test_beta_sharpens_the_corner():
    x = np.array([0.0, np.log(3) / 2, -np.log(3) / 2])
    assert np.allclose(
        softplus(x, beta=2.0),
        [np.log(2) / 2, np.log(4) / 2, np.log(4 / 3) / 2],
        rtol=1e-12,
    )
    assert np.allclose(
        softplus(np.array([-30.0, 1000.0]), beta=0.5),
        [2 * np.log1p(np.exp(-15)), 1000],
        rtol=1e-12,
        atol=0,
    )


def test_the_two_sides_differ_by_x():
    # log(1 + exp(x)) - log(1 + exp(-x)) = x
    x = np.random.default_rng(0).normal(scale=10, size=(3, 4, 5))
    assert np.allclose(softplus(x) - softplus(-x), x)


def test_the_measured_slope_is_the_sigmoid():
    x = np.linspace(-6, 6, 13)
    h = 1e-6
    slope = (softplus(x + h) - softplus(x - h)) / (2 * h)
    assert np.allclose(slope, 1 / (1 + np.exp(-x)))


def test_the_array_stays_as_it_was():
    x = np.array([-1.0, 1.0])
    softplus(x, beta=2.0)
    assert np.array_equal(x, [-1, 1])


def test_it_is_written_without_logaddexp():
    tree = ast.parse(Path(_module.__file__).read_text())
    assert not any(
        isinstance(node, ast.Attribute) and node.attr == "logaddexp"
        for node in ast.walk(tree)
    )
