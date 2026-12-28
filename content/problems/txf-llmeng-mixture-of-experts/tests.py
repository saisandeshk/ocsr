import numpy as np
from solution import mixture, route

rng = np.random.default_rng(0)


class Expert:
    """A layer that notes with which words it was called."""

    def __init__(self, d):
        self.A, self.calls = rng.normal(size=(d, d)), []

    def __call__(self, x):
        self.calls.append(x.copy())
        return np.tanh(x @ self.A)


def test_the_best_experts_come_first():
    x, W = np.eye(2), np.array([[1.0, 3.0, 2.0], [5.0, 0.0, 9.0]])
    chosen, weights = route(x, W, 2)
    assert chosen.tolist() == [[1, 2], [2, 0]]
    want = 1 / (1 + np.exp([-1.0, -4.0]))
    np.testing.assert_allclose(weights, np.stack([want, 1 - want], axis=1))


def test_the_weights_add_up_to_one_over_the_chosen():
    _, weights = route(rng.normal(size=(20, 5)), rng.normal(size=(5, 8)), 3)
    assert weights.shape == (20, 3)
    np.testing.assert_allclose(weights.sum(axis=1), 1)


def test_equal_scores_go_to_the_smaller_number():
    chosen, weights = route(np.ones((1, 1)), np.array([[2.0, 7.0, 2.0, 7.0]]), 3)
    assert chosen.tolist() == [[1, 3, 0]]


def test_the_mixture_agrees_with_going_word_by_word():
    N, d, E = 30, 4, 6
    x, W, experts = (
        rng.normal(size=(N, d)),
        rng.normal(size=(d, E)),
        [Expert(d) for _ in range(E)],
    )
    out = mixture(x, W, experts, 2)
    for n in range(N):
        scores = x[n] @ W
        best = np.argsort(-scores)[:2]
        w = np.exp(scores[best]) / np.exp(scores[best]).sum()
        np.testing.assert_allclose(
            out[n], sum(w[i] * np.tanh(x[n] @ experts[e].A) for i, e in enumerate(best))
        )


def test_every_expert_is_called_at_most_once_with_its_words():
    x, W, experts = (
        rng.normal(size=(50, 3)),
        rng.normal(size=(3, 5)),
        [Expert(3) for _ in range(5)],
    )
    mixture(x, W, experts, 2)
    chosen, _ = route(x, W, 2)
    for e, expert in enumerate(experts):
        assert len(expert.calls) == 1
        np.testing.assert_array_equal(
            expert.calls[0], x[(np.asarray(chosen) == e).any(axis=1)]
        )


def test_an_expert_without_words_is_not_called():
    experts = [Expert(2) for _ in range(3)]
    mixture(np.ones((4, 2)), np.array([[1.0, 0.0, 2.0], [1.0, 0.0, 2.0]]), experts, 1)
    assert [len(e.calls) for e in experts] == [0, 0, 1]


def test_with_all_experts_everybody_takes_part():
    x, W = rng.normal(size=(5, 3)), np.zeros((3, 4))
    out = mixture(x, W, [lambda x, c=c: c * x for c in range(4)], 4)
    np.testing.assert_allclose(out, 1.5 * x)


def test_scores_far_apart_do_not_overflow():
    _, weights = route(np.ones((1, 1)), np.array([[1000.0, -1000.0, 999.0]]), 3)
    np.testing.assert_allclose(
        weights, [[1 / (1 + np.exp(-1)), 1 - 1 / (1 + np.exp(-1)), 0]], atol=1e-12
    )


def test_the_words_are_not_changed():
    x = rng.normal(size=(3, 2))
    before = x.copy()
    mixture(x, rng.normal(size=(2, 2)), [lambda y: y * 0, lambda y: y * 2], 2)
    np.testing.assert_array_equal(x, before)
