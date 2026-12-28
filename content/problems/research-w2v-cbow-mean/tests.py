import numpy as np

from _load import load_solution

mod = load_solution(__file__)
cbow_step, examples = mod.cbow_step, mod.examples


def some_vectors(seed, N=7, D=3):
    return np.random.default_rng(seed).normal(size=(2, N, D))


def plain_loss(V, U, context, o):
    h = sum(V[c] for c in context) / len(context)
    e = np.exp(U @ h)
    return -np.log(e[o] / e.sum())


def test_the_loss_is_that_of_the_mean_vector():
    V, U = some_vectors(0)
    for context, o in (([1, 4], 2), ([3], 3), ([5, 5, 0], 6)):
        assert np.isclose(cbow_step(V, U, context, o)[0], plain_loss(V, U, context, o))


def test_the_gradients_agree_with_small_steps():
    V, U = some_vectors(1)
    for context, o in (([1, 4, 6], 2), ([2, 2, 5], 0)):
        _, dV, dU = cbow_step(V, U, context, o)
        assert dV.shape == dU.shape == V.shape
        for i in np.ndindex(V.shape):
            step = np.zeros_like(V)
            step[i] = 1e-5
            assert np.isclose(
                dV[i],
                (
                    plain_loss(V + step, U, context, o)
                    - plain_loss(V - step, U, context, o)
                )
                / 2e-5,
                atol=1e-7,
            )
            assert np.isclose(
                dU[i],
                (
                    plain_loss(V, U + step, context, o)
                    - plain_loss(V, U - step, context, o)
                )
                / 2e-5,
                atol=1e-7,
            )


def test_a_word_that_is_there_twice_gets_two_shares():
    V, U = some_vectors(2)
    _, dV, _ = cbow_step(V, U, [4, 1, 4], 0)
    assert np.allclose(dV[4], 2 * dV[1]) and np.any(dV[1] != 0)
    assert np.all(dV[[0, 2, 3, 5, 6]] == 0)


def test_the_order_of_the_context_does_not_matter():
    V, U = some_vectors(3)
    one, other = cbow_step(V, U, [1, 2, 3], 5), cbow_step(V, U, [3, 1, 2], 5)
    assert (
        np.isclose(one[0], other[0])
        and np.allclose(one[1], other[1])
        and np.allclose(one[2], other[2])
    )


def test_the_words_around_each_place():
    assert examples([7, 8, 9], 1) == [([8], 7), ([7, 9], 8), ([8], 9)]
    assert examples([1, 2, 3, 2, 5], 2) == [
        ([2, 3], 1),
        ([1, 3, 2], 2),
        ([1, 2, 2, 5], 3),
        ([2, 3, 5], 2),
        ([3, 2], 5),
    ]


def test_a_window_can_be_wider_than_the_text():
    assert examples([4, 6, 4], 10) == [([6, 4], 4), ([4, 4], 6), ([4, 6], 4)]


def test_small_steps_against_the_gradient_learn_a_text():
    ids = [0, 1, 2, 3, 0, 4, 2, 5] * 3
    V, U = some_vectors(4, N=6, D=5) / 10
    before = np.array([V, U])
    first = np.mean([cbow_step(V, U, c, o)[0] for c, o in examples(ids, 1)])
    assert np.array_equal(before, [V, U])
    for _ in range(60):
        for context, o in examples(ids, 1):
            _, dV, dU = cbow_step(V, U, context, o)
            V, U = V - 0.2 * dV, U - 0.2 * dU
    last = np.mean([cbow_step(V, U, c, o)[0] for c, o in examples(ids, 1)])
    assert np.isclose(first, np.log(6), atol=0.1) and last < 1.1
