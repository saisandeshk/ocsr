import numpy as np
import pytest
from solution import lopsided, shampoo_step, start

rng = np.random.default_rng(0)


def test_the_state_has_a_matrix_for_each_side():
    L, R = start((2, 3), eps=0.5)
    np.testing.assert_allclose(L, 0.5 * np.eye(2))
    np.testing.assert_allclose(R, 0.5 * np.eye(3))


def test_one_number_is_divided_by_its_size():
    # L = R = 16 with eps 0: 16 ** -0.25 is a half on each side
    W, _ = shampoo_step(
        np.array([[1.0]]), np.array([[4.0]]), start((1, 1), eps=0.0), lr=0.1
    )
    np.testing.assert_allclose(W, [[1 - 0.1]])


def test_both_matrices_add_up_the_gradients():
    G1, G2 = rng.normal(size=(2, 3, 5))
    W, state = shampoo_step(np.zeros((3, 5)), G1, start((3, 5), eps=0.1), lr=0.1)
    _, (L, R) = shampoo_step(W, G2, state, lr=0.1)
    np.testing.assert_allclose(L, 0.1 * np.eye(3) + G1 @ G1.T + G2 @ G2.T)
    np.testing.assert_allclose(R, 0.1 * np.eye(5) + G1.T @ G1 + G2.T @ G2)


def test_the_first_step_makes_all_directions_equal():
    U, _, Vt = np.linalg.svd(rng.normal(size=(5, 3)), full_matrices=False)
    G = U @ np.diag([200.0, 7.0, 0.5]) @ Vt
    W, state = shampoo_step(np.zeros((5, 3)), G, start((5, 3), eps=1e-9), lr=2.0)
    np.testing.assert_allclose(W, -2 * U @ Vt, atol=1e-4)
    before, after = lopsided(G, state)
    assert before == pytest.approx(400) and after == pytest.approx(1.0, abs=1e-3)


def test_lopsided_is_the_largest_over_the_smallest():
    # L ** -0.25 halves the first row: (6, 4) becomes (3, 4).
    before, after = lopsided(np.diag([6.0, 4.0]), (np.diag([16.0, 1.0]), np.eye(2)))
    assert before == pytest.approx(1.5) and after == pytest.approx(4 / 3)


def test_earlier_gradients_make_later_steps_smaller():
    G, W, state, moves = (
        rng.normal(size=(4, 4)),
        np.zeros((4, 4)),
        start((4, 4), eps=1e-9),
        [],
    )
    for _ in range(4):
        new, state = shampoo_step(W, G, state, lr=1.0)
        moves.append(np.linalg.norm(new - W))
        W = new
    np.testing.assert_allclose(moves, moves[0] / np.sqrt(np.arange(1, 5)), rtol=0.01)


def test_it_finds_the_bottom_of_a_lopsided_valley():
    A, target, W, state = (
        np.diag([1.0, 0.01]),
        rng.normal(size=(2, 3)),
        np.zeros((2, 3)),
        start((2, 3)),
    )
    for _ in range(300):
        W, state = shampoo_step(W, A @ (W - target), state, lr=1.0)
    np.testing.assert_allclose(W, target, atol=0.05)


def test_nothing_that_is_passed_in_changes():
    W, G = rng.normal(size=(2, 2, 3))
    state = start((2, 3))
    kept = [a.copy() for a in (W, G, *state)]
    shampoo_step(W, G, state, 0.1)
    lopsided(G, state)
    for now, then in zip((W, G, *state), kept):
        np.testing.assert_array_equal(now, then)
