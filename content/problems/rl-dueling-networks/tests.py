import numpy as np

from _load import load_solution

mod = load_solution(__file__)
dueling, dueling_backward = mod.dueling, mod.dueling_backward


def test_the_values_by_hand():
    got = dueling(
        np.array([[10.0], [0.0]]), np.array([[1.0, 2.0, 6.0], [-1.0, 0.0, 1.0]])
    )
    np.testing.assert_allclose(got, [[8, 9, 13], [-1, 0, 1]])


def test_the_mean_of_a_row_is_the_value_of_the_state():
    rng = np.random.default_rng(0)
    V, A = rng.normal(size=(6, 1)), rng.normal(size=(6, 4))
    np.testing.assert_allclose(dueling(V, A).mean(axis=1, keepdims=True), V)


def test_the_same_for_all_advantages_changes_nothing():
    rng = np.random.default_rng(1)
    V, A = rng.normal(size=(3, 1)), rng.normal(size=(3, 5))
    np.testing.assert_allclose(
        dueling(V, A + np.array([[7.0], [-3.0], [100.0]])), dueling(V, A)
    )


def test_the_gradients_by_hand():
    gV, gA = dueling_backward(np.array([[0.0, 0.0, 3.0, 0.0], [1.0, 1.0, 1.0, 1.0]]))
    np.testing.assert_allclose(gV, [[3], [4]])
    np.testing.assert_allclose(gA, [[-0.75, -0.75, 2.25, -0.75], [0, 0, 0, 0]])


def test_the_gradients_against_small_changes():
    rng, h = np.random.default_rng(2), 1e-6
    V, A, g = rng.normal(size=(4, 1)), rng.normal(size=(4, 3)), rng.normal(size=(4, 3))
    gV, gA = dueling_backward(g)
    assert gV.shape == (4, 1) and gA.shape == (4, 3)
    for w, got in ((V, gV), (A, gA)):
        for i in np.ndindex(w.shape):
            old = w[i]
            w[i] = old + h
            up = (dueling(V, A) * g).sum()
            w[i] = old - h
            down = (dueling(V, A) * g).sum()
            w[i] = old
            assert abs((up - down) / (2 * h) - got[i]) < 1e-6


def test_one_step_moves_all_actions():
    V, A, g = np.zeros((1, 1)), np.zeros((1, 5)), np.array([[0.0, -1.0, 0.0, 0.0, 0.0]])
    gV, gA = dueling_backward(g)
    np.testing.assert_allclose(dueling(V - gV, A - gA), [[0.8, 1.8, 0.8, 0.8, 0.8]])


def test_a_single_action_is_the_value_itself():
    np.testing.assert_allclose(dueling(np.array([[4.0]]), np.array([[9.0]])), [[4]])
    gV, gA = dueling_backward(np.array([[2.0]]))
    assert gV[0, 0] == 2 and gA[0, 0] == 0


def test_nothing_passed_in_is_changed():
    V, A, g = (
        np.ones((2, 1)),
        np.arange(6.0).reshape(2, 3),
        np.arange(6.0).reshape(2, 3),
    )
    dueling(V, A)
    dueling_backward(g)
    np.testing.assert_array_equal(V, np.ones((2, 1)))
    np.testing.assert_array_equal(A, np.arange(6.0).reshape(2, 3))
    np.testing.assert_array_equal(g, A)
