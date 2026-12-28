import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
selective_step, selective_scan = _module.selective_step, _module.selective_scan


def _random(T=7, N=3, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=T),
        rng.normal(size=T),
        -rng.uniform(0.1, 3, size=N),
        *rng.normal(size=(2, T, N)),
    ]


def _word_by_word(x, delta_raw, A, B, C):
    """The definition: hold each word for its time, and read the state."""
    h, y = np.zeros(len(A)), []
    for t in range(len(x)):
        delta = np.log(1 + np.exp(delta_raw[t]))
        for n in range(len(A)):
            keep = np.exp(delta * A[n])
            h[n] = keep * h[n] + (keep - 1) / A[n] * B[t, n] * x[t]
        y.append(C[t] @ h)
    return y


def test_the_step_by_hand():
    # log(1 + e ** 0) = log 2, and log(1 + e ** log 3) = log 4.
    assert np.allclose(
        selective_step(np.array([0.0, np.log(3)])), [np.log(2), np.log(4)]
    )
    assert isinstance(selective_step(0.5), float)


def test_the_step_at_both_ends():
    with np.errstate(over="raise", invalid="raise"):
        got = selective_step(np.array([1000.0, 40.0, -40.0, -100.0]))
    assert np.allclose(got[:2], [1000, 40])
    # Far below 0 the softplus is e ** raw.
    assert np.allclose(got[2:], np.exp([-40.0, -100.0]), rtol=1e-9, atol=0)


def test_large_steps_replace_and_tiny_steps_keep():
    ones = np.ones((4, 1))
    got = selective_scan(
        np.array([3.0, 9.0, 4.0, 8.0]),
        np.array([50.0, -50, 50, -50]),
        np.array([-1.0]),
        ones,
        ones,
    )
    assert np.allclose(got, [3, 3, 4, 4])


def test_one_word_by_hand():
    # The step is log 2. With A = -1 half of the input gets in,
    # with A = -2 it is (1 - 1/4) / 2 = 3/8.
    got = selective_scan(
        np.array([8.0]),
        np.zeros(1),
        np.array([-1.0, -2.0]),
        np.ones((1, 2)),
        np.array([[1.0, 10.0]]),
    )
    assert np.allclose(got, [4 + 30])


def test_word_by_word_gives_the_same():
    for T, N in ((1, 4), (7, 3), (4, 4), (20, 1)):
        arrays = _random(T, N, seed=T)
        got = selective_scan(*arrays)
        assert got.shape == (T,)
        assert np.allclose(got, _word_by_word(*arrays))


def test_no_word_sees_a_later_one():
    x, *rest = _random(seed=1)
    before = selective_scan(x, *rest)
    x[4:] += 10
    after = selective_scan(x, *rest)
    assert np.allclose(after[:4], before[:4])
    assert not np.any(np.isclose(after[4:], before[4:]))


def test_there_is_no_loop_over_the_words():
    tree = ast.parse(Path(_module.__file__).read_text())
    assert not any(
        isinstance(node, (ast.For, ast.While, ast.comprehension))
        for node in ast.walk(tree)
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=2)
    before = [a.copy() for a in arrays]
    selective_scan(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
