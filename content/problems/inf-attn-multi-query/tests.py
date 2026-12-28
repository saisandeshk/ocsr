import numpy as np

from _load import load_solution

multi_query_attention = load_solution(__file__).multi_query_attention


def some(T, D, H, d, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=s) for s in ((T, D), (D, H * d), (D, d), (D, d), (H * d, D))
    ]


def by_loops(X, W_Q, W_K, W_V, W_O, H, mask=None):
    T, d = len(X), W_K.shape[1]
    out = np.zeros((T, H * d))
    for h in range(H):
        for t in range(T):
            q = X[t] @ W_Q[:, h * d : (h + 1) * d]
            seen = [j for j in range(T) if mask is None or mask[t][j]]
            e = [np.exp(q @ (X[j] @ W_K) / np.sqrt(d)) for j in seen]
            out[t, h * d : (h + 1) * d] = sum(
                w * (X[j] @ W_V) for w, j in zip(e, seen)
            ) / sum(e)
    return out @ W_O


def test_a_single_token_gives_the_shared_values_to_each_head():
    X = np.array([[1.0, 0.0, 1.0, 0.0]])
    W_V = np.array([[1.0, 5.0], [0, 0], [2.0, 7.0], [0, 0]])
    out = multi_query_attention(X, np.ones((4, 4)), np.ones((4, 2)), W_V, np.eye(4), 2)
    assert np.allclose(out, [[3.0, 12.0, 3.0, 12.0]])


def test_each_head_asks_its_own_question():
    X, W_K, W_V = np.eye(2), np.array([[1.0], [-1.0]]), np.array([[10.0], [20.0]])
    out = multi_query_attention(
        X, np.array([[50.0, -50.0], [50.0, -50.0]]), W_K, W_V, np.eye(2), 2
    )
    assert np.allclose(out, [[10.0, 20.0], [10.0, 20.0]])


def test_the_sizes_need_not_fit_each_other():
    # 3 heads of 2 numbers for tokens of 7 numbers.
    given = some(5, 7, 3, 2)
    out = multi_query_attention(*given, 3)
    assert out.shape == (5, 7) and np.allclose(out, by_loops(*given, 3))


def test_every_number_agrees_with_loops():
    for T, D, H, d in ((4, 8, 2, 4), (6, 8, 4, 2), (3, 5, 1, 5)):
        given = some(T, D, H, d, seed=T)
        assert np.allclose(multi_query_attention(*given, H), by_loops(*given, H))


def test_what_the_mask_hides_is_not_seen():
    mask = np.tril(np.ones((5, 5), dtype=int))
    given = some(5, 6, 3, 2, seed=1)
    out = multi_query_attention(*given, 3, mask=mask)
    assert np.allclose(out, by_loops(*given, 3, mask))
    later = given[0].copy()
    later[3:] += 100.0
    assert np.allclose(
        multi_query_attention(later, *given[1:], 3, mask=mask)[:3], out[:3]
    )


def test_a_mask_of_yes_and_no():
    mask = np.array([[True, False, True], [True, True, True], [False, False, True]])
    given = some(3, 4, 2, 2, seed=2)
    assert np.allclose(
        multi_query_attention(*given, 2, mask=mask), by_loops(*given, 2, mask)
    )


def test_large_scores_do_not_overflow():
    X, W_Q, W_K, W_V, W_O = some(4, 6, 2, 3, seed=3)
    with np.errstate(over="raise", invalid="raise"):
        out = multi_query_attention(100 * X, 10 * W_Q, W_K, W_V, W_O, 2)
    assert np.isfinite(out).all()


def test_nothing_that_was_passed_in_is_changed():
    given = some(4, 6, 2, 3)
    mask = np.tril(np.ones((4, 4)))
    before = [a.copy() for a in (*given, mask)]
    multi_query_attention(*given, 2, mask=mask)
    assert all(np.array_equal(a, b) for a, b in zip((*given, mask), before))
