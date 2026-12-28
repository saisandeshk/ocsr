import numpy as np
from solution import convert, turn_halves, turn_neighbors

rng = np.random.default_rng(0)


def test_a_quarter_turn_of_neighbors():
    x = np.array([[1.0, 0.0, 0.0, 5.0]])
    np.testing.assert_allclose(
        turn_neighbors(x, np.full((1, 2), np.pi / 2)), [[0, 1, -5, 0]], atol=1e-12
    )


def test_a_quarter_turn_of_halves():
    x = np.array([[1.0, 0.0, 0.0, 5.0]])
    # The pairs are (1, 0) and (0, 5)
    np.testing.assert_allclose(
        turn_halves(x, np.full((1, 2), np.pi / 2)), [[0, -5, 1, 0]], atol=1e-12
    )


def test_every_row_and_every_pair_has_its_own_angle():
    x, angles = rng.normal(size=(5, 6)), rng.normal(size=(5, 3))
    got = turn_neighbors(x, angles)
    for t in range(5):
        for i in range(3):
            c, s = np.cos(angles[t, i]), np.sin(angles[t, i])
            a, b = x[t, 2 * i], x[t, 2 * i + 1]
            np.testing.assert_allclose(
                got[t, 2 * i : 2 * i + 2], [a * c - b * s, a * s + b * c]
            )


def test_both_ways_are_the_same_up_to_the_order():
    x, angles = rng.normal(size=(4, 8)), rng.normal(size=(4, 4))
    order = [0, 2, 4, 6, 1, 3, 5, 7]
    np.testing.assert_allclose(
        turn_halves(x[:, order], angles), turn_neighbors(x, angles)[:, order]
    )


def test_turning_keeps_the_length():
    x, angles = rng.normal(size=(3, 10)), rng.normal(size=(3, 5))
    for turn in (turn_neighbors, turn_halves):
        np.testing.assert_allclose(
            np.linalg.norm(turn(x, angles), axis=1), np.linalg.norm(x, axis=1)
        )


def test_the_rows_of_one_head_are_reordered():
    W = np.arange(6.0)[:, None]
    assert convert(W, 1).ravel().tolist() == [0, 2, 4, 1, 3, 5]


def test_the_rows_stay_inside_of_their_head():
    W = np.arange(8.0)[:, None]
    assert convert(W, 2).ravel().tolist() == [0, 2, 1, 3, 4, 6, 5, 7]


def test_a_converted_model_has_the_same_scores():
    heads, d, D, T = 3, 4, 5, 6
    Q, K = rng.normal(size=(2, heads * d, D))
    words, angles = rng.normal(size=(T, D)), rng.normal(size=(T, d // 2))

    def scores(turn, Q, K):
        q, k = (np.split(words @ W.T, heads, axis=1) for W in (Q, K))
        return np.array([turn(a, angles) @ turn(b, angles).T for a, b in zip(q, k)])

    want = scores(turn_neighbors, Q, K)
    np.testing.assert_allclose(
        scores(turn_halves, convert(Q, heads), convert(K, heads)), want
    )
    assert np.abs(scores(turn_halves, Q, K) - want).max() > 0.1


def test_nothing_that_is_passed_in_changes():
    x, W, angles = (
        rng.normal(size=(2, 4)),
        rng.normal(size=(8, 3)),
        rng.normal(size=(2, 2)),
    )
    before = x.copy(), W.copy()
    turn_neighbors(x, angles)
    turn_halves(x, angles)
    convert(W, 2)
    np.testing.assert_array_equal(x, before[0])
    np.testing.assert_array_equal(W, before[1])
