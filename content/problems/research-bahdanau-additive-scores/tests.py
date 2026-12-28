import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
additive_scores = _module.additive_scores


def _random(I=3, J=5, d_s=4, d_h=6, a=2, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=shape)
        for shape in ((I, d_s), (J, d_h), (a, d_s), (a, d_h), (a,))
    ]


def test_one_state_and_two_words_by_hand():
    # W s is [1, -1] and U h is [0, 1] and [-1, 0],
    # so the hidden layers are tanh of [1, 0] and [0, -1].
    s, W = np.array([1.0]), np.array([[1.0], [-1.0]])
    H, U = np.array([[0.0, 1.0], [-1.0, 0.0]]), np.eye(2)
    assert np.allclose(
        additive_scores(s, H, W, U, np.array([3.0, 5.0])),
        [3 * np.tanh(1), -5 * np.tanh(1)],
    )


def test_one_state_gives_a_score_for_each_word():
    s, H, W, U, v = _random()
    assert additive_scores(s[0], H, W, U, v).shape == (5,)


def test_every_state_with_every_word():
    s, H, W, U, v = _random(seed=1)
    got = additive_scores(s, H, W, U, v)
    assert got.shape == (3, 5)
    for i in range(3):
        for j in range(5):
            assert np.isclose(got[i, j], v @ np.tanh(W @ s[i] + U @ H[j]))


def test_equal_lengths_do_not_pair_up():
    # With as many states as words, adding row to row gives only the diagonal.
    s, H, W, U, v = _random(I=4, J=4, a=4, d_s=4, d_h=4, seed=2)
    got = additive_scores(s, H, W, U, v)
    assert got.shape == (4, 4)
    for i in range(4):
        assert np.allclose(got[i], [v @ np.tanh(W @ s[i] + U @ h) for h in H])


def test_a_row_is_the_result_for_its_state():
    s, H, W, U, v = _random(seed=3)
    got = additive_scores(s, H, W, U, v)
    for i in range(3):
        assert np.allclose(got[i], additive_scores(s[i], H, W, U, v))


def test_the_scores_are_bounded_by_v():
    s, H, W, U, v = _random(seed=4)
    got = additive_scores(1e6 * s, H, W, U, v)
    assert np.all(np.abs(got) <= np.abs(v).sum() + 1e-9)


def test_there_is_no_loop_over_the_pairs():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "score all pairs at once"
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=5)
    before = [a.copy() for a in arrays]
    additive_scores(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
