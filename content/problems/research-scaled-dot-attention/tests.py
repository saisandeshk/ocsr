import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(__file__).scaled_dot_product_attention


def _random(seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(3, 4)), rng.normal(size=(5, 4)), rng.normal(size=(5, 2))


def test_without_a_scale_it_is_the_square_root():
    # d is 4, so the scores 2 log 3 and 0 become log 3 and 0,
    # and the weights are 3/4 and 1/4.
    Q, K = np.array([[2.0, 0, 0, 0]]), np.array([[np.log(3), 5, 0, 0], [0, 0, 5, 0]])
    assert np.allclose(
        scaled_dot_product_attention(Q, K, np.array([[8.0], [4.0]])), [[7]]
    )


def test_the_scale_divides_the_scores():
    # The scores are 3 log 3 and 0.
    Q, K, V = (
        np.array([[3.0]]),
        np.array([[np.log(3)], [0.0]]),
        np.array([[1.0], [0.0]]),
    )
    assert np.allclose(scaled_dot_product_attention(Q, K, V, scale=3), [[3 / 4]])
    assert np.allclose(scaled_dot_product_attention(Q, K, V, scale=1), [[27 / 28]])


def test_each_query_on_its_own():
    Q, K, V = _random()
    got = scaled_dot_product_attention(Q, K, V, scale=0.7)
    assert got.shape == (3, 2)
    for i in range(3):
        e = np.exp(K @ Q[i] / 0.7)
        assert np.allclose(got[i], e @ V / e.sum())


def test_a_large_scale_gives_the_average():
    Q, K, V = _random(seed=1)
    assert np.allclose(
        scaled_dot_product_attention(Q, K, V, scale=1e9),
        np.tile(V.mean(axis=0), (3, 1)),
    )


def test_a_scale_of_zero_is_a_lookup():
    Q, K, V = _random(seed=2)
    best = (Q @ K.T).argmax(axis=1)
    assert np.allclose(scaled_dot_product_attention(Q, K, V, scale=0), V[best])


def test_equally_good_keys_share_the_first_place():
    Q, K = np.array([[1.0, 0.0]]), np.array([[2.0, 0.0], [2.0, 9.0], [1.0, 0.0]])
    V = np.array([[10.0], [20.0], [99.0]])
    for scale in (0, 1e-3):
        assert np.allclose(scaled_dot_product_attention(Q, K, V, scale=scale), [[15]])


def test_a_tiny_scale_does_not_break_anything():
    Q, K, V = _random(seed=3)
    want = scaled_dot_product_attention(Q, K, V, scale=0)
    # In the last case the scores themselves are too large for a float once
    # they are divided.
    with np.errstate(over="ignore", invalid="raise"):
        for factor, scale in ((1, 1e-10), (1, 1e-300), (1e10, 1e-300)):
            assert np.allclose(
                scaled_dot_product_attention(factor * Q, K, V, scale=scale), want
            )


def test_a_smaller_scale_gives_the_best_key_more():
    Q, K, _ = _random(seed=4)
    best = (Q @ K.T).argmax(axis=1)
    shares = [
        scaled_dot_product_attention(Q, K, np.eye(5), scale=s)[range(3), best]
        for s in (8, 4, 2, 1, 0.5)
    ]
    assert np.all(np.diff(shares, axis=0) > 0)


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=5)
    before = [a.copy() for a in arrays]
    scaled_dot_product_attention(*arrays, scale=0)
    scaled_dot_product_attention(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
