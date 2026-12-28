import numpy as np

from _load import load_solution

_module = load_solution(__file__)
empty_state = _module.empty_state
absorb = _module.absorb
finish = _module.finish


def attention(Q, K, V):
    """All at once, row by row."""
    out = []
    for q in Q:
        s = K @ q / np.sqrt(len(q))
        w = np.exp(s - s.max())
        out.append(w @ V / w.sum())
    return np.array(out)


def some(B, T, d, d_v, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(B, d)), rng.normal(size=(T, d)), rng.normal(size=(T, d_v))


def walk(Q, K, V, cuts):
    state = empty_state(len(Q), V.shape[1])
    for k, v in zip(np.split(K, cuts), np.split(V, cuts)):
        state = absorb(state, Q, k, v)
    return state


def test_the_state_after_one_tile_by_hand():
    # Scores 2 * 1 / 2 = 1 and 2 * 3 / 2 = 3 with d = 4.
    Q, K = np.array([[2.0, 0, 0, 0]]), np.array([[1.0, 9, 9, 9], [3.0, 9, 9, 9]])
    m, l, o = absorb(empty_state(1, 1), Q, K, np.array([[10.0], [20.0]]))
    assert np.allclose(m, [3.0]) and np.allclose(l, [1 + np.exp(-2)])
    assert np.allclose(o, [[20 + 10 * np.exp(-2)]])


def test_a_larger_score_comes_later():
    Q, K, V = np.array([[1.0]]), np.array([[0.0], [2.0]]), np.array([[1.0], [0.0]])
    m, l, o = walk(Q, K, V, [1])
    assert (
        np.allclose(m, [2.0])
        and np.allclose(l, [1 + np.exp(-2)])
        and np.allclose(o, [[np.exp(-2)]])
    )


def test_a_larger_score_came_earlier():
    Q, K, V = np.array([[1.0]]), np.array([[2.0], [0.0]]), np.array([[0.0], [1.0]])
    m, l, o = walk(Q, K, V, [1])
    assert (
        np.allclose(m, [2.0])
        and np.allclose(l, [1 + np.exp(-2)])
        and np.allclose(o, [[np.exp(-2)]])
    )


def test_the_end_is_ordinary_attention():
    Q, K, V = some(5, 12, 3, 4)
    for cuts in ([], [6], [1, 2, 9], range(1, 12)):
        got = finish(walk(Q, K, V, cuts))
        assert got.shape == (5, 4) and np.allclose(got, attention(Q, K, V))


def test_each_query_has_a_measure_of_its_own():
    # The first query likes the first tile, the second one the second tile.
    Q, K, V = (
        np.array([[3.0], [-3.0]]),
        np.array([[2.0], [-2.0]]),
        np.array([[1.0, 0.0], [0.0, 1.0]]),
    )
    assert np.allclose(finish(walk(Q, K, V, [1])), attention(Q, K, V))


def test_the_order_of_the_tiles_does_not_matter():
    Q, K, V = some(3, 10, 4, 2, seed=1)
    turned = finish(walk(Q, K[::-1], V[::-1], [3, 7]))
    assert np.allclose(turned, finish(walk(Q, K, V, [5])))


def test_large_scores_in_both_directions():
    Q, V = np.array([[1.0]]), np.array([[1.0], [2.0], [4.0]])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        up = finish(walk(Q, np.array([[-1500.0], [0.0], [1500.0]]), V, [1, 2]))
        low = finish(walk(Q, np.array([[-2000.0], [-2000.0], [-3000.0]]), V, [1, 2]))
    assert np.allclose(up, [[4.0]]) and np.allclose(low, [[1.5]])


def test_nothing_that_was_passed_in_is_changed():
    Q, K, V = some(2, 6, 3, 3, seed=2)
    state = absorb(empty_state(2, 3), Q, K[:3], V[:3])
    given = [*state, Q, K, V]
    before = [a.copy() for a in given]
    absorb(state, Q, 5 * K[3:], V[3:])
    finish(state)
    assert all(np.array_equal(a, b) for a, b in zip(given, before))
