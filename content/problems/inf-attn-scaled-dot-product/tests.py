import numpy as np

from _load import load_solution

_module = load_solution(__file__)
to_additive, attention = _module.to_additive, _module.scaled_dot_product_attention


def _random(*batch, T_q=4, T_k=6, d_k=5, d_v=3, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=(*batch, *shape))
        for shape in ((T_q, d_k), (T_k, d_k), (T_k, d_v))
    ]


def test_ones_and_zeros_become_zeros_and_infinities():
    want = [[0, -np.inf], [-np.inf, 0]]
    for mask in ([[1, 0], [0, 1]], np.eye(2), np.eye(2, dtype=bool)):
        got = to_additive(mask)
        assert np.array_equal(got, want)
        assert np.issubdtype(got.dtype, np.floating)


def test_a_softmax_by_hand():
    # d_k is 1. The scores are 0 and log 3, so the weights are 1/4 and 3/4.
    output, weights = attention(
        np.array([[1.0]]), np.array([[0.0], [np.log(3)]]), np.array([[4.0], [8.0]])
    )
    assert np.allclose(weights, [[0.25, 0.75]])
    assert np.allclose(output, [[7]])


def test_the_width_is_divided_out():
    # d_k is 4. The products are 0 and 2 log 3,
    # and divided by the root of 4 they are 0 and log 3 again.
    K = np.array([[0.0, 0, 0, 0], [np.log(3), 0, 0, 0]])
    _, weights = attention(np.array([[2.0, 0, 0, 0]]), K, K)
    assert np.allclose(weights, [[0.25, 0.75]])


def test_hidden_words_might_as_well_not_exist():
    Q, K, V = _random()
    seen = np.array([True, False, True, True, False, True])
    output, weights = attention(Q, K, V, seen)
    want, want_weights = attention(Q, K[seen], V[seen])
    assert np.allclose(output, want)
    assert np.allclose(weights[:, seen], want_weights)
    assert np.all(weights[:, ~seen] == 0)


def test_a_mask_of_ones_hides_nothing():
    Q, K, V = _random(2, 3, seed=1)
    output, weights = attention(Q, K, V, np.ones((4, 6)))
    want, want_weights = attention(Q, K, V)
    assert output.shape == (2, 3, 4, 3) and weights.shape == (2, 3, 4, 6)
    assert np.allclose(output, want) and np.allclose(weights, want_weights)


def test_who_sees_nothing_gets_zeros():
    Q, K, V = _random(T_q=3, T_k=3, seed=2)
    with np.errstate(all="raise", under="ignore"):
        output, weights = attention(Q, K, V, [[0, 0, 0], [0, 1, 0], [0, 1, 1]])
    assert np.array_equal(weights[0], [0, 0, 0])
    assert np.array_equal(output[0], [0, 0, 0])
    assert np.allclose(output[1], V[1])
    assert np.allclose(weights.sum(axis=1), [0, 1, 1])


def test_large_scores_do_not_overflow():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        _, weights = attention(
            np.array([[1.0]]),
            np.array([[3000.0], [2999.0], [-3000.0]]),
            np.eye(3),
            [1, 1, 1],
        )
        _, low = attention(
            np.array([[1.0]]), np.array([[-3000.0], [-3000.0]]), np.eye(2)
        )
    p = 1 / (1 + np.exp(-1))
    assert np.allclose(weights, [[p, 1 - p, 0]])
    assert np.allclose(low, [[0.5, 0.5]])


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=3), np.tril(np.ones((4, 6)))]
    before = [a.copy() for a in arrays]
    attention(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
