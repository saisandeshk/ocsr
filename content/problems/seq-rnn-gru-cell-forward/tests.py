import numpy as np

from _load import load_solution

gru_cell_forward = load_solution(__file__).gru_cell_forward

OPEN, CLOSED = 40.0, -40.0


def some(N, D, H, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=s)
        for s in ((N, D), (N, H), (3 * H, D), (3 * H, H), (3 * H,), (3 * H,))
    ]


def held(reset, update, x=0.0, h=0.5):
    """One step of a cell with one number whose gates are held by their biases."""
    W_ih, W_hh = np.array([[0.0], [0.0], [1.0]]), np.array([[0.0], [0.0], [2.0]])
    bias = np.array([reset, update, 0.0])
    return gru_cell_forward(
        np.array([[x]]), np.array([[h]]), W_ih, W_hh, bias, np.zeros(3)
    )[0, 0]


def test_an_open_update_gate_keeps_the_old():
    assert np.isclose(held(OPEN, OPEN, x=9.0), 0.5)


def test_a_closed_update_gate_takes_the_new():
    assert np.isclose(held(OPEN, CLOSED, x=0.3), np.tanh(0.3 + 2 * 0.5))


def test_a_closed_reset_gate_leaves_the_memory_out():
    assert np.isclose(held(CLOSED, CLOSED, x=0.3), np.tanh(0.3))


def test_half_of_each():
    assert np.isclose(held(OPEN, 0.0, x=0.3), 0.5 * 0.5 + 0.5 * np.tanh(1.3))


def test_the_new_memory_has_the_shape_of_the_old_one():
    assert gru_cell_forward(*some(5, 3, 4)).shape == (5, 4)


def test_every_number_agrees_with_the_formulas():
    x, h, W_ih, W_hh, b_ih, b_hh = some(2, 3, 4, seed=1)
    got = gru_cell_forward(x, h, W_ih, W_hh, b_ih, b_hh)
    for n, j in np.ndindex(2, 4):
        a = [W_ih[j + 4 * p] @ x[n] + b_ih[j + 4 * p] for p in range(3)]
        m = [W_hh[j + 4 * p] @ h[n] + b_hh[j + 4 * p] for p in range(3)]
        r, z = (1 / (1 + np.exp(-a[p] - m[p])) for p in (0, 1))
        assert np.isclose(got[n, j], z * h[n, j] + (1 - z) * np.tanh(a[2] + r * m[2]))


def test_the_memory_stays_between_minus_1_and_1():
    x, h, *weights = some(2, 3, 5, seed=4)
    h = np.tanh(h)
    for _ in range(100):
        h = gru_cell_forward(x * 20, h, *weights)
    assert (np.abs(h) <= 1).all()


def test_nothing_that_was_passed_in_is_changed():
    given = some(2, 3, 4)
    before = [a.copy() for a in given]
    gru_cell_forward(*given)
    assert all(np.array_equal(a, b) for a, b in zip(given, before))
