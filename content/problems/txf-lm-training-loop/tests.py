import numpy as np

from _load import load_solution

_module = load_solution(__file__)
step, train = _module.train_output_head_one_step, _module.train_output_head
loss_of = load_solution("txf-lm-next-token-cross-entropy").next_token_cross_entropy_loss


def _random(seed=0, B=2, T=5, d=3, V=7):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(B, T, d)),
        rng.integers(0, V, size=(B, T)),
        rng.normal(size=(V, d)),
    )


def test_one_step_by_hand():
    # One exercise: vector [2], answer word 1.
    # Both words have p = 1/2, so the errors are [1/2, -1/2].
    W, loss = step(np.array([[2.0], [7.0]]), np.array([0, 1]), np.zeros((2, 1)), lr=0.1)
    assert np.isclose(loss, np.log(2)) and np.allclose(W, [[-0.1], [0.1]])


def test_the_gradient_by_finite_differences():
    h, ids, W = _random()
    lr = 0.5
    got = (W - step(h, ids, W, lr)[0]) / lr
    assert got.shape == W.shape
    for i in np.ndindex(*W.shape):
        ends = []
        for e in (1e-5, -1e-5):
            other = W.copy()
            other[i] += e
            ends.append(loss_of(h @ other.T, ids))
        assert np.isclose(got[i], (ends[0] - ends[1]) / 2e-5, atol=1e-8)


def test_the_loss_belongs_to_the_old_table():
    h, ids, W = _random(1)
    new, loss = step(h, ids, W, 0.3)
    assert np.isclose(loss, loss_of(h @ W.T, ids)) and loss_of(h @ new.T, ids) < loss


def test_the_given_table_is_not_changed():
    h, ids, W = _random(2)
    before = W.copy()
    train(h, ids, W, 0.3, 5)
    assert np.array_equal(W, before)


def test_several_steps_are_steps_in_a_row():
    h, ids, W = _random(3)
    got, losses = train(h, ids, W, 0.2, 4)
    want = []
    for _ in range(4):
        W, loss = step(h, ids, W, 0.2)
        want.append(loss)
    assert np.allclose(got, W) and np.allclose(losses, want) and len(losses) == 4


def test_a_text_is_learned_by_heart():
    rng = np.random.default_rng(4)
    ids = rng.integers(0, 10, size=(3, 8))
    h = rng.normal(size=(3, 8, 40))
    W, losses = train(h, ids, np.zeros((10, 40)), 1.0, 300)
    assert np.isclose(losses[0], np.log(10)) and losses[-1] < 0.05
    assert np.array_equal((h @ W.T).argmax(axis=-1)[:, :-1], ids[:, 1:])


def test_two_answers_to_one_question():
    # The positions 0 and 1 have the same vector, and are followed by the words 1 and 2.
    h = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    W, losses = train(h, np.array([0, 1, 2]), np.zeros((4, 2)), 2.0, 2000)
    p = np.exp(W @ h[0]) / np.exp(W @ h[0]).sum()
    assert np.isclose(losses[-1], np.log(2), atol=1e-2) and np.allclose(
        p, [0, 0.5, 0.5, 0], atol=1e-2
    )


def test_the_last_position_teaches_nothing():
    h, ids, W = _random(5)
    before = step(h, ids, W, 0.3)[0]
    h[:, -1] = 1000
    assert np.allclose(step(h, ids, W, 0.3)[0], before)


def test_no_steps_at_all():
    h, ids, W = _random(6)
    got, losses = train(h, ids, W, 0.3, 0)
    assert np.array_equal(got, W) and losses == []
