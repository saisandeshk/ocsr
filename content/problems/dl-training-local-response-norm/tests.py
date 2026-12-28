import ast
from pathlib import Path

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
local_response_norm = _module.local_response_norm


def by_hand(x, k, alpha, beta, n):
    """The formula, one channel after the other."""
    out = np.empty(x.shape)
    for c in range(x.shape[1]):
        near = [j for j in range(x.shape[1]) if abs(j - c) <= n // 2]
        out[:, c] = x[:, c] / (k + alpha * sum(x[:, j] ** 2 for j in near)) ** beta
    return out


def test_five_channels_by_hand():
    # The sums are 1 + 1, 1 + 1 + 100, 1 + 100 + 1, and so on back.
    # k adds 1, and beta takes the root.
    x = np.array([1.0, 1.0, 10.0, 1.0, 1.0]).reshape(1, 5, 1, 1)
    got = local_response_norm(x, k=1.0, alpha=1.0, beta=0.5, n=3).ravel()
    assert np.allclose(got, np.array([1, 1, 10, 1, 1]) / np.sqrt([3, 103, 103, 103, 3]))


def test_a_window_of_one_sees_only_itself():
    x = np.array([3.0, 4.0]).reshape(1, 2, 1, 1)
    got = local_response_norm(x, k=1.0, alpha=1.0, beta=1.0, n=1)
    assert np.allclose(got.ravel(), [3 / 10, 4 / 17])


def test_a_weak_channel_keeps_its_sign():
    x = np.array([-2.0, 0.0, 2.0]).reshape(1, 3, 1, 1)
    got = local_response_norm(x, k=1.0, alpha=2.0, beta=1.0, n=3)
    assert np.allclose(got.ravel(), [-2 / 9, 0, 2 / 9])


@pytest.mark.parametrize("n", [1, 3, 4, 5, 7, 31])
def test_every_width_of_the_window(n):
    x = np.random.default_rng(n).normal(size=(2, 8, 3, 4))
    want = by_hand(x, 1.5, 0.3, 0.6, n)
    assert np.allclose(local_response_norm(x, k=1.5, alpha=0.3, beta=0.6, n=n), want)


def test_the_constants_of_alexnet_are_the_defaults():
    x = np.random.default_rng(0).normal(scale=50, size=(2, 9, 3, 3))
    assert np.allclose(local_response_norm(x), by_hand(x, 2.0, 1e-4, 0.75, 5))


def test_images_and_places_do_not_mix():
    x = np.zeros((2, 4, 3, 3))
    x[0, 1, 2, 0] = 10.0
    got = local_response_norm(x + 1, k=1.0, alpha=1.0, beta=1.0, n=3)
    far = local_response_norm(np.ones((2, 4, 3, 3)), k=1.0, alpha=1.0, beta=1.0, n=3)
    touched = np.zeros(x.shape, dtype=bool)
    touched[0, :3, 2, 0] = True
    assert np.allclose(got[~touched], far[~touched])
    assert not np.isclose(got[touched], far[touched]).any()


@pytest.mark.parametrize(
    "wrong", [{"k": 0}, {"alpha": -1e-4}, {"beta": 0.0}, {"n": 0}, {"n": -5}]
)
def test_constants_have_to_be_positive(wrong):
    with pytest.raises(ValueError):
        local_response_norm(np.ones((1, 2, 1, 1)), **wrong)


def test_it_is_written_without_a_loop():
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(
        isinstance(node, loops)
        for node in ast.walk(ast.parse(Path(_module.__file__).read_text()))
    )


def test_the_array_stays_as_it_was():
    x = np.arange(4.0).reshape(1, 4, 1, 1)
    local_response_norm(x)
    assert np.array_equal(x.ravel(), [0, 1, 2, 3])
