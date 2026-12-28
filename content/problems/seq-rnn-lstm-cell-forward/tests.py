import numpy as np

from _load import load_solution

lstm_cell_forward = load_solution(__file__).lstm_cell_forward

OPEN, CLOSED = 40.0, -40.0


def some(N, D, H, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=s)
        for s in ((N, D), (N, H), (N, H), (4 * H, D), (4 * H, H), (4 * H,), (4 * H,))
    ]


def held(write, keep, new, show, c=0.5, h=0.3):
    """One step of a cell with one number whose four parts are held by their biases."""
    zero = np.zeros((4, 1))
    parts = np.array([write, keep, new, show])
    h, c = lstm_cell_forward(
        np.zeros((1, 1)),
        np.array([[h]]),
        np.array([[c]]),
        zero,
        zero,
        parts,
        np.zeros(4),
    )
    return h[0, 0], c[0, 0]


def test_closed_for_the_new_and_open_for_the_old():
    h, c = held(CLOSED, OPEN, 9.0, OPEN)
    assert np.isclose(c, 0.5) and np.isclose(h, np.tanh(0.5))


def test_the_old_is_forgotten_and_the_new_written():
    _, c = held(OPEN, CLOSED, -0.7, OPEN)
    assert np.isclose(c, np.tanh(-0.7))


def test_old_and_new_are_added():
    _, c = held(0.0, 0.0, 1.0, OPEN)
    assert np.isclose(c, 0.5 * 0.5 + 0.5 * np.tanh(1.0))


def test_a_closed_output_shows_nothing_and_loses_nothing():
    h, c = held(CLOSED, OPEN, 0.0, CLOSED)
    assert np.isclose(h, 0) and np.isclose(c, 0.5)


def test_the_shapes_of_both_memories():
    h, c = lstm_cell_forward(*some(5, 3, 4))
    assert h.shape == (5, 4) and c.shape == (5, 4)


def test_every_number_agrees_with_the_formulas():
    x, h, c, W_ih, W_hh, b_ih, b_hh = some(2, 3, 4, seed=1)
    got_h, got_c = lstm_cell_forward(x, h, c, W_ih, W_hh, b_ih, b_hh)
    for n, j in np.ndindex(2, 4):
        a = [
            W_ih[j + 4 * p] @ x[n]
            + W_hh[j + 4 * p] @ h[n]
            + b_ih[j + 4 * p]
            + b_hh[j + 4 * p]
            for p in range(4)
        ]
        i, f, o = (1 / (1 + np.exp(-a[p])) for p in (0, 1, 3))
        cell = f * c[n, j] + i * np.tanh(a[2])
        assert np.isclose(got_c[n, j], cell) and np.isclose(
            got_h[n, j], o * np.tanh(cell)
        )


def test_a_sequence_does_not_know_its_neighbors():
    x, h, c, *weights = some(4, 3, 2, seed=3)
    together = lstm_cell_forward(x, h, c, *weights)
    alone = [
        lstm_cell_forward(x[i : i + 1], h[i : i + 1], c[i : i + 1], *weights)
        for i in range(4)
    ]
    assert np.allclose(together[0], np.vstack([a[0] for a in alone]))
    assert np.allclose(together[1], np.vstack([a[1] for a in alone]))


def test_nothing_that_was_passed_in_is_changed():
    given = some(2, 3, 4)
    before = [a.copy() for a in given]
    lstm_cell_forward(*given)
    assert all(np.array_equal(a, b) for a, b in zip(given, before))
