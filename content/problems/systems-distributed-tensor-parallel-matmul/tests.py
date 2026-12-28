import numpy as np
from solution import numbers_sent, on_one_card, parallel_attention, share_out

rng = np.random.default_rng(0)
T, D, H, W = 5, 6, 4, 3
WEIGHTS = {name: rng.normal(size=(D, H * W)) for name in ("W_Q", "W_K", "W_V")} | {
    "W_O": rng.normal(size=(H * W, D))
}
X = rng.normal(size=(T, D))


def by_loops(x):
    """Attention head by head and word by word."""
    out = np.zeros((T, H * W))
    for h in range(H):
        own = slice(h * W, (h + 1) * W)
        q, k, v = (x @ WEIGHTS[name][:, own] for name in ("W_Q", "W_K", "W_V"))
        for t in range(T):
            e = np.exp([q[t] @ k[s] / np.sqrt(W) for s in range(t + 1)])
            out[t, own] = sum(e[s] / e.sum() * v[s] for s in range(t + 1))
    return out @ WEIGHTS["W_O"]


def test_each_card_gets_the_parts_of_its_heads():
    parts = share_out(WEIGHTS, 2)
    assert len(parts) == 2
    np.testing.assert_array_equal(parts[1]["W_K"], WEIGHTS["W_K"][:, 6:])
    np.testing.assert_array_equal(parts[0]["W_O"], WEIGHTS["W_O"][:6])
    assert parts[0]["W_Q"].shape == (D, 6) and parts[1]["W_O"].shape == (6, D)


def test_one_card_does_everything_alone():
    np.testing.assert_allclose(parallel_attention(X, WEIGHTS, W, 1), by_loops(X))


def test_any_number_of_cards_gives_the_same():
    for P in (2, 4):
        np.testing.assert_allclose(parallel_attention(X, WEIGHTS, W, P), by_loops(X))


def test_the_part_of_a_card_is_the_sum_over_its_heads():
    first, second = (on_one_card(X, part, W) for part in share_out(WEIGHTS, 2))
    assert first.shape == (T, D)
    quarter = [on_one_card(X, part, W) for part in share_out(WEIGHTS, 4)]
    np.testing.assert_allclose(first, quarter[0] + quarter[1])
    np.testing.assert_allclose(second, quarter[2] + quarter[3])


def test_no_word_sees_a_later_one():
    changed = X.copy()
    changed[3:] += 5
    a, b = (parallel_attention(x, WEIGHTS, W, 2) for x in (X, changed))
    np.testing.assert_allclose(a[:3], b[:3])
    assert np.abs(a[3:] - b[3:]).max() > 0.1


def test_large_scores_do_not_overflow():
    big = WEIGHTS | {"W_Q": 1000 * WEIGHTS["W_Q"]}
    assert np.isfinite(parallel_attention(X, big, W, 2)).all()


def test_the_later_exchange_needs_the_width_of_the_words():
    assert numbers_sent(10, 64, 8, 16, early=False) == 640
    assert numbers_sent(10, 64, 8, 16, early=True) == 1280


def test_nothing_that_is_passed_in_changes():
    before, x = {k: v.copy() for k, v in WEIGHTS.items()}, X.copy()
    parallel_attention(X, WEIGHTS, W, 2)
    np.testing.assert_array_equal(X, x)
    for name, M in before.items():
        np.testing.assert_array_equal(WEIGHTS[name], M)
