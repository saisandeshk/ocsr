import ast
import inspect

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
pool_sentence = _module.pool_sentence

MODES = ("cls", "mean", "max", "last")
# Two sentences of 2 and 3 tokens, and a last position that is padding for both.
HIDDEN = np.array(
    [
        [[1.0, -4.0, 0.5], [3.0, -2.0, 0.1], [90.0, 91.0, 92.0], [93.0, 94.0, 95.0]],
        [[5.0, -9.0, 2.0], [7.0, -3.0, 2.0], [0.0, -6.0, 8.0], [96.0, 97.0, 98.0]],
    ]
)
MASK = np.array([[1, 1, 0, 0], [1, 1, 1, 0]])


def test_the_first_token():
    assert np.array_equal(
        pool_sentence(HIDDEN, MASK, "cls"), [[1, -4, 0.5], [5, -9, 2]]
    )


def test_the_mean_of_the_real_tokens():
    assert np.allclose(pool_sentence(HIDDEN, MASK, "mean"), [[2, -3, 0.3], [4, -6, 4]])


def test_the_largest_of_the_real_tokens():
    # The second column is negative everywhere, so a 0 in the padding would win.
    assert np.array_equal(
        pool_sentence(HIDDEN, MASK, "max"), [[3, -2, 0.5], [7, -3, 8]]
    )


def test_the_last_real_token_of_each_sentence():
    assert np.array_equal(
        pool_sentence(HIDDEN, MASK, "last"), [[3, -2, 0.1], [0, -6, 8]]
    )


@pytest.mark.parametrize("mode", MODES)
def test_the_padding_can_hold_anything(mode):
    want = pool_sentence(HIDDEN, MASK, mode)
    for value in (0.0, -1e6, np.inf, np.nan):
        other = np.where(MASK[:, :, None] == 1, HIDDEN, value)
        assert np.allclose(pool_sentence(other, MASK, mode), want)


@pytest.mark.parametrize("mode", MODES)
def test_a_longer_batch_gives_the_same_vector(mode):
    alone = pool_sentence(HIDDEN[:1, :2], MASK[:1, :2], mode)
    assert np.allclose(pool_sentence(HIDDEN, MASK, mode)[:1], alone)


@pytest.mark.parametrize("mode", MODES)
def test_the_mask_may_hold_booleans(mode):
    assert np.allclose(
        pool_sentence(HIDDEN, MASK.astype(bool), mode),
        pool_sentence(HIDDEN, MASK, mode),
    )


def test_without_padding_it_is_the_usual_mean_and_maximum():
    hidden, mask = (
        np.random.default_rng(0).normal(size=(5, 3, 7)),
        np.ones((5, 3), dtype=int),
    )
    assert np.allclose(pool_sentence(hidden, mask, "mean"), hidden.mean(axis=1))
    assert np.allclose(pool_sentence(hidden, mask, "max"), hidden.max(axis=1))
    assert np.allclose(pool_sentence(hidden, mask, "last"), hidden[:, 2])


def test_a_way_that_does_not_exist_is_refused():
    with pytest.raises(ValueError):
        pool_sentence(HIDDEN, MASK, "median")


def test_no_loop_over_the_sentences():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "pool all sentences at once"
    )


def test_the_arrays_stay_as_they_were():
    hidden, mask = HIDDEN.copy(), MASK.copy()
    for mode in MODES:
        pool_sentence(hidden, mask, mode)
    assert np.array_equal(hidden, HIDDEN)
    assert np.array_equal(mask, MASK)
