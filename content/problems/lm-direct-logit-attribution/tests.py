import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
head_outputs, direct_logit_attribution = (
    _module.head_outputs,
    _module.direct_logit_attribution,
)


def test_two_heads_by_hand():
    # Head 0 uses rows 0 and 1 with [1, 2], head 1 uses rows 2 and 3 with [3, 0].
    W_O = np.array([[1.0, 0, 0], [0, 1, 0], [1, 1, 1], [9, 9, 9]])
    assert np.allclose(
        head_outputs(np.array([1.0, 2, 3, 0]), W_O, 2), [[1, 2, 0], [3, 3, 3]]
    )


def test_the_heads_add_up_to_the_layer():
    rng = np.random.default_rng(0)
    z, W_O = rng.normal(size=12), rng.normal(size=(12, 5))
    for num_heads in (1, 2, 3, 4, 12):
        got = head_outputs(z, W_O, num_heads)
        assert got.shape == (num_heads, 5) and np.allclose(got.sum(axis=0), z @ W_O)


def test_a_head_writes_what_the_layer_writes_without_the_others():
    rng = np.random.default_rng(1)
    z, W_O = rng.normal(size=12), rng.normal(size=(12, 7))
    got = head_outputs(z, W_O, 3)
    for h in range(3):
        alone = np.zeros(12)
        alone[4 * h : 4 * h + 4] = z[4 * h : 4 * h + 4]
        assert np.allclose(got[h], alone @ W_O)


def test_terms_by_hand():
    # The direction is [1, 0, 2] - [0, 1, 2] = [1, -1, 0],
    # and everything is divided by 2.
    W_U = np.array([[1.0, 5.0, 0.0], [0.0, 5.0, 1.0], [2.0, 5.0, 2.0]])
    got = direct_logit_attribution(np.array([[4.0, 0, 7], [1, 3, 0]]), W_U, 0, 2, 2.0)
    assert np.allclose(got, [2, -1])


def test_the_terms_add_up_to_the_real_difference():
    rng = np.random.default_rng(2)
    components, W_U = rng.normal(size=(9, 6)), rng.normal(size=(6, 11))
    stream = components.sum(axis=0)
    scale = np.sqrt(np.mean(stream**2))
    logits = stream / scale @ W_U
    got = direct_logit_attribution(components, W_U, 3, 8, scale)
    assert got.shape == (9,) and np.isclose(got.sum(), logits[3] - logits[8])


def test_the_two_words_exchanged_turn_the_signs():
    rng = np.random.default_rng(3)
    components, W_U = rng.normal(size=(4, 6)), rng.normal(size=(6, 5))
    there, back = (
        direct_logit_attribution(components, W_U, a, b, 1.7)
        for a, b in ((1, 4), (4, 1))
    )
    assert np.allclose(there, -back) and np.abs(there).min() > 0


def test_a_part_that_helps_both_words_equally_counts_nothing():
    W_U = np.array([[1.0, 1.0], [3.0, -3.0]])
    assert np.allclose(
        direct_logit_attribution(np.array([[8.0, 0.0]]), W_U, 0, 1, 1.0), [0]
    )


def test_no_loops_are_used():
    for f in (head_outputs, direct_logit_attribution):
        nodes = ast.walk(ast.parse(inspect.getsource(f)))
        assert not any(
            isinstance(n, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp))
            for n in nodes
        )


def test_the_arguments_stay_as_they_were():
    rng = np.random.default_rng(4)
    z, W_O, W_U = rng.normal(size=4), rng.normal(size=(4, 3)), rng.normal(size=(3, 5))
    keep = z.copy(), W_O.copy(), W_U.copy()
    direct_logit_attribution(head_outputs(z, W_O, 2), W_U, 0, 1, 2.0)
    assert all(
        np.array_equal(a, b) for a, b in zip((z, W_O, W_U), keep)
    ) and z.shape == (4,)
