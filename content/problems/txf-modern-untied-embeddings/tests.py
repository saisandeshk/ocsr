import numpy as np

from _load import load_solution

_module = load_solution(__file__)
output_projection_tied = _module.output_projection_tied
output_projection_untied = _module.output_projection_untied
tied_embedding_gradient = _module.tied_embedding_gradient


def test_scores_by_hand():
    # Three words with two numbers each.
    table = np.array([[1.0, 0], [0, 1], [2, 3]])
    for project in (output_projection_tied, output_projection_untied):
        assert np.allclose(project(np.array([[5.0, 7]]), table), [[5, 7, 31]])


def test_scores_for_a_batch_of_texts():
    rng = np.random.default_rng(0)
    hidden, table = rng.normal(size=(2, 5, 4)), rng.normal(size=(9, 4))
    want = np.einsum("btd,vd->btv", hidden, table)
    assert np.allclose(output_projection_tied(hidden, table), want)
    assert np.allclose(output_projection_untied(hidden, table), want)


def test_a_word_that_occurs_twice_collects_both():
    grad = tied_embedding_gradient(
        np.array([1, 1, 0]),
        np.array([[1.0, 2], [10, 20], [7, 7]]),
        np.zeros((3, 2)),
        np.zeros((3, 4)),
    )
    assert np.allclose(grad, [[7, 7], [11, 22], [0, 0], [0, 0]])


def test_at_the_end_every_word_gets_a_part():
    # One place: the gradient at each word is its gradient at the scores times
    # the hidden vector.
    grad = tied_embedding_gradient(
        np.array([0]),
        np.zeros((1, 2)),
        np.array([[2.0, 3]]),
        np.array([[0.5, -1, 0.5]]),
    )
    assert np.allclose(grad, [[1, 1.5], [-2, -3], [1, 1.5]])


def _loss_and_gradient(E, W, ids, targets):
    """A tiny model: look up, tanh(x W), project with the same table,
    mean cross entropy."""
    x = E[ids]
    hidden = np.tanh(x @ W)
    logits = output_projection_tied(hidden, E)
    logp = logits - np.log(np.exp(logits).sum(axis=-1, keepdims=True))
    right = np.eye(len(E))[targets]
    grad_logits = (np.exp(logp) - right) / targets.size
    grad_embedded = (grad_logits @ E * (1 - hidden**2)) @ W.T
    return -(logp * right).sum() / targets.size, tied_embedding_gradient(
        ids, grad_embedded, hidden, grad_logits
    )


def test_the_gradient_of_a_whole_model():
    # Compared with central differences.
    # The texts repeat words, and word 4 occurs in none of them.
    rng = np.random.default_rng(1)
    E, W = rng.normal(size=(5, 3)), rng.normal(size=(3, 3))
    ids, targets = (
        np.array([[0, 1, 1, 3], [1, 2, 0, 1]]),
        np.array([[1, 1, 3, 2], [2, 0, 1, 1]]),
    )
    grad = _loss_and_gradient(E, W, ids, targets)[1]
    assert grad.shape == E.shape
    want = np.zeros_like(E)
    for place in np.ndindex(E.shape):
        step = np.zeros_like(E)
        step[place] = 1e-5
        up, down = (
            _loss_and_gradient(E + step, W, ids, targets)[0],
            _loss_and_gradient(E - step, W, ids, targets)[0],
        )
        want[place] = (up - down) / 2e-5
    assert np.allclose(grad, want, atol=1e-8)
    assert np.all(grad[4] != 0)


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(2)
    arrays = [
        np.array([0, 2, 2]),
        rng.normal(size=(3, 4)),
        rng.normal(size=(3, 4)),
        rng.normal(size=(3, 6)),
    ]
    before = [a.copy() for a in arrays]
    tied_embedding_gradient(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
