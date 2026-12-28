import numpy as np

from _load import load_solution

_module = load_solution(__file__)
apply_rope, decode_step = _module.apply_rope, _module.decode_step


def _weights(seed=0, d_model=6, d=4):
    return np.random.default_rng(seed).normal(size=(3, d_model, d))


def _whole_text(X, W_Q, W_K, W_V, window=None):
    """Attention over the whole text at once, with a causal mask and a window
    of so many words."""
    T, d = len(X), W_Q.shape[1]
    theta = 10000.0 ** (-np.arange(0, d, 2) / d)

    def turned(x):
        z = (x[:, 0::2] + 1j * x[:, 1::2]) * np.exp(1j * np.arange(T)[:, None] * theta)
        return np.stack([z.real, z.imag], axis=-1).reshape(T, d)

    scores = turned(X @ W_Q) @ turned(X @ W_K).T / np.sqrt(d)
    distance = np.arange(T)[:, None] - np.arange(T)
    scores[(distance < 0) | (distance >= (window or T))] = -np.inf
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True) @ (X @ W_V)


def test_one_vector_by_hand():
    # One radian at position 1, and the second pair turns by 1/100.
    got = apply_rope(np.array([1.0, 0.0, 0.0, 2.0]), 1)
    assert got.shape == (4,)
    assert np.allclose(got, [np.cos(1), np.sin(1), -2 * np.sin(0.01), 2 * np.cos(0.01)])


def test_position_zero_changes_nothing():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert np.allclose(apply_rope(x, 0), x)


def test_many_vectors_at_positions_in_any_order():
    x = np.random.default_rng(1).normal(size=(4, 6))
    got = apply_rope(x, [7, 0, 300, 7])
    assert got.shape == (4, 6)
    for row, position, vector in zip(got, (7, 0, 300, 7), x):
        assert np.allclose(row, apply_rope(vector, position))


def test_another_base_turns_at_other_speeds():
    # The speeds are 1 and 100^(-1/2) = 1/10.
    got = apply_rope(np.array([1.0, 0.0, 1.0, 0.0]), 2, base=100.0)
    assert np.allclose(got, [np.cos(2), np.sin(2), np.cos(0.2), np.sin(0.2)])


def test_the_first_word_reads_itself():
    W_Q, W_K, W_V = _weights()
    x, empty = np.arange(6.0), np.empty((0, 4))
    out, K, V = decode_step(x, 0, empty, empty, W_Q, W_K, W_V)
    assert out.shape == (4,) and np.allclose(out, x @ W_V)
    assert np.allclose(K, [x @ W_K]) and np.allclose(V, [x @ W_V])


def test_word_after_word_is_the_whole_text_at_once():
    W = _weights(2)
    X = np.random.default_rng(3).normal(size=(9, 6))
    want, K, V = _whole_text(X, *W), np.empty((0, 4)), np.empty((0, 4))
    for t, x in enumerate(X):
        out, K, V = decode_step(x, t, K, V, *W)
        assert np.allclose(out, want[t])
    assert K.shape == V.shape == (9, 4)


def test_a_cache_that_has_lost_its_oldest_words():
    W = _weights(4)
    X = np.random.default_rng(5).normal(size=(12, 6))
    want, K, V = _whole_text(X, *W, window=4), np.empty((0, 4)), np.empty((0, 4))
    for t, x in enumerate(X):
        out, K, V = decode_step(x, t, K[-3:], V[-3:], *W)
        assert len(K) <= 4 and np.allclose(out, want[t])


def test_a_text_that_starts_later_gives_the_same_answers():
    # Only distances count, so all positions can be shifted together.
    W = _weights(6)
    X = np.random.default_rng(7).normal(size=(5, 6))
    results = []
    for start in (0, 1000):
        K = V = np.empty((0, 4))
        for t, x in enumerate(X):
            out, K, V = decode_step(x, start + t, K, V, *W)
        results.append(out)
    assert np.allclose(*results)


def test_the_old_entries_stay_as_they_are():
    W = _weights(8)
    rng = np.random.default_rng(9)
    x, K, V = rng.normal(size=6), rng.normal(size=(3, 4)), rng.normal(size=(3, 4))
    keep = K.copy(), V.copy(), x.copy()
    _, new_K, new_V = decode_step(x, 3, K, V, *W)
    assert np.array_equal(new_K[:3], keep[0]) and np.array_equal(new_V[:3], keep[1])
    assert (
        np.array_equal(K, keep[0])
        and np.array_equal(V, keep[1])
        and np.array_equal(x, keep[2])
    )
    assert np.allclose(new_V[3], x @ W[2])
