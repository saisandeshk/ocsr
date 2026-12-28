import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
context_vector, context_backward = _module.context_vector, _module.context_backward


def _random(*batch, seed=0):
    """Five words of length 3, and a gradient for the context."""
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(*batch, 3)),
        rng.dirichlet(np.ones(5), size=batch or None),
        rng.normal(size=(*batch, 5, 3)),
    )


def test_two_words_by_hand():
    assert np.allclose(
        context_vector(
            np.array([0.25, 0.75]), np.array([[4.0, 0.0, 8.0], [0.0, 4.0, 8.0]])
        ),
        [1, 3, 8],
    )


def test_all_attention_on_one_word_gives_its_vector():
    _, _, H = _random()
    assert np.allclose(context_vector(np.array([0.0, 0.0, 1.0, 0.0, 0.0]), H), H[2])


def test_the_sentences_of_a_batch_do_not_mix():
    grad_c, weights, H = _random(4)
    context = context_vector(weights, H)
    grad_weights, grad_H = context_backward(grad_c, weights, H)
    assert context.shape == (4, 3)
    for b in range(4):
        assert np.allclose(context[b], sum(weights[b, j] * H[b, j] for j in range(5)))
        single = context_backward(grad_c[b], weights[b], H[b])
        assert np.allclose(grad_weights[b], single[0])
        assert np.allclose(grad_H[b], single[1])


def test_the_gradients_have_the_shapes_of_the_inputs():
    for batch in ((), (4,)):
        grad_c, weights, H = _random(*batch)
        grad_weights, grad_H = context_backward(grad_c, weights, H)
        assert grad_weights.shape == weights.shape
        assert grad_H.shape == H.shape


def test_a_word_without_attention_learns_nothing():
    grad_c, _, H = _random(seed=1)
    _, grad_H = context_backward(grad_c, np.array([0.5, 0.0, 0.5, 0.0, 0.0]), H)
    assert np.allclose(
        grad_H, [grad_c / 2, 0 * grad_c, grad_c / 2, 0 * grad_c, 0 * grad_c]
    )


def test_the_gradients_agree_with_small_steps():
    # The loss is sum(grad_c * context), so its gradient for the context is grad_c.
    grad_c, weights, H = _random(2, seed=2)
    loss = lambda: (grad_c * context_vector(weights, H)).sum()
    h = 1e-6
    for x, grad in zip((weights, H), context_backward(grad_c, weights, H)):
        for at in np.ndindex(x.shape):
            old = x[at]
            x[at] = old + h
            above = loss()
            x[at] = old - h
            below = loss()
            x[at] = old
            assert np.isclose(grad[at], (above - below) / (2 * h), atol=1e-7)


def test_there_is_no_loop_over_the_words():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "sum over all words at once"
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(4, seed=3)
    before = [a.copy() for a in arrays]
    grad_c, weights, H = arrays
    context_vector(weights, H)
    context_backward(grad_c, weights, H)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
