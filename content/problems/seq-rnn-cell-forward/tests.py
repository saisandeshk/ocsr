import numpy as np

from _load import load_solution

rnn_cell_forward = load_solution(__file__).rnn_cell_forward


def some(N, D, H, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s) for s in ((N, D), (N, H), (H, D), (H, H), (H,), (H,))]


def test_one_number_by_hand():
    one = np.ones((1, 1))
    got = rnn_cell_forward(
        2 * one, 3 * one, 0.1 * one, 0.2 * one, np.array([0.3]), np.array([-0.4])
    )
    assert np.allclose(got, np.tanh(0.2 + 0.6 + 0.3 - 0.4))


def test_the_new_memory_has_the_shape_of_the_old_one():
    assert rnn_cell_forward(*some(5, 3, 4)).shape == (5, 4) and rnn_cell_forward(
        *some(1, 7, 2)
    ).shape == (1, 2)


def test_every_number_agrees_with_the_formula():
    x, h, W_ih, W_hh, b_ih, b_hh = some(3, 2, 4, seed=1)
    got = rnn_cell_forward(x, h, W_ih, W_hh, b_ih, b_hh)
    for n, j in np.ndindex(3, 4):
        inside = sum(x[n, d] * W_ih[j, d] for d in range(2)) + sum(
            h[n, k] * W_hh[j, k] for k in range(4)
        )
        assert np.isclose(got[n, j], np.tanh(inside + b_ih[j] + b_hh[j]))


def test_all_lengths_are_equal():
    x, h, W_ih, W_hh, b_ih, b_hh = some(3, 3, 3, seed=2)
    want = np.tanh((W_ih @ x.T + W_hh @ h.T).T + b_ih + b_hh)
    assert np.allclose(rnn_cell_forward(x, h, W_ih, W_hh, b_ih, b_hh), want)


def test_a_sequence_does_not_know_its_neighbors():
    x, h, *weights = some(4, 3, 2, seed=3)
    together = rnn_cell_forward(x, h, *weights)
    alone = [rnn_cell_forward(x[i : i + 1], h[i : i + 1], *weights) for i in range(4)]
    assert np.allclose(together, np.vstack(alone))


def test_the_memory_stays_between_minus_1_and_1():
    x, h, *weights = some(2, 3, 5, seed=4)
    for _ in range(200):
        h = rnn_cell_forward(x * 50, h, *weights)
    assert (np.abs(h) <= 1).all()


def test_nothing_that_was_passed_in_is_changed():
    given = some(2, 3, 4)
    before = [a.copy() for a in given]
    rnn_cell_forward(*given)
    assert all(np.array_equal(a, b) for a, b in zip(given, before))
