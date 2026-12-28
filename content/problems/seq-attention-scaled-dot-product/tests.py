import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(__file__).scaled_dot_product_attention


def _random(*batch, T_q=3, T_k=5, d_k=4, d_v=2, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(*batch, *shape))
        for shape in ((T_q, d_k), (T_k, d_k), (T_k, d_v))
    )


def test_two_keys_by_hand():
    # d_k is 4, so the scores 2 log 3 and 0 become log 3 and 0,
    # and the weights are 3/4 and 1/4.
    q, k = np.array([[2.0, 0, 0, 0]]), np.array([[np.log(3), 9, 0, 0], [0, 0, 9, 0]])
    output, weights = scaled_dot_product_attention(
        q, k, np.array([[8.0, 0.0, 4.0], [0.0, 4.0, 4.0]])
    )
    assert np.allclose(weights, [[0.75, 0.25]])
    assert np.allclose(output, [[6, 1, 4]])


def test_equal_keys_give_the_plain_mean():
    q, _, v = _random()
    output, weights = scaled_dot_product_attention(q, np.ones((5, 4)), v)
    assert np.allclose(weights, 0.2)
    assert np.allclose(output, v.mean(axis=0))


def test_every_length_may_be_another():
    output, weights = scaled_dot_product_attention(
        *_random(6, T_q=3, T_k=5, d_k=4, d_v=2)
    )
    assert output.shape == (6, 3, 2)
    assert weights.shape == (6, 3, 5)
    assert np.allclose(weights.sum(axis=-1), 1)


def test_one_query_and_one_key_at_a_time():
    q, k, v = _random()
    output, weights = scaled_dot_product_attention(q, k, v)
    for i in range(3):
        e = np.array(
            [np.exp(sum(q[i] * k[j]) / 2) for j in range(5)]
        )  # the square root of 4 is 2
        assert np.allclose(weights[i], e / e.sum())
        assert np.allclose(output[i], sum(e[j] * v[j] for j in range(5)) / e.sum())


def test_a_batch_with_heads_is_many_single_ones():
    q, k, v = _random(2, 3)
    output, weights = scaled_dot_product_attention(q, k, v)
    for b in range(2):
        for h in range(3):
            single = scaled_dot_product_attention(q[b, h], k[b, h], v[b, h])
            assert np.allclose(output[b, h], single[0])
            assert np.allclose(weights[b, h], single[1])


def test_a_hidden_key_gets_nothing():
    q, k, v = _random(2)
    mask = np.zeros((3, 5))
    mask[:, 1] = -np.inf
    output, weights = scaled_dot_product_attention(q, k, v, mask=mask)
    others = [0, 2, 3, 4]
    without = scaled_dot_product_attention(q, k[:, others], v[:, others])
    assert np.all(weights[:, :, 1] == 0)
    assert np.allclose(weights[:, :, others], without[1])
    assert np.allclose(output, without[0])


def test_the_mask_is_added_after_the_division():
    # All scores are 0. Adding log 3 to one of two gives 3/4 and 1/4,
    # if nothing divides it.
    q, k = np.zeros((1, 4)), np.zeros((2, 4))
    _, weights = scaled_dot_product_attention(
        q, k, np.zeros((2, 1)), mask=np.array([[np.log(3), 0.0]])
    )
    assert np.allclose(weights, [[0.75, 0.25]])


def test_long_vectors_do_not_make_the_weights_sharp():
    # With the square root the largest weight is much the same for 4
    # and for 1024 numbers.
    largest = []
    for d_k in (4, 1024):
        _, weights = scaled_dot_product_attention(*_random(200, T_k=5, d_k=d_k, seed=1))
        largest.append(weights.max(axis=-1).mean())
    assert abs(largest[0] - largest[1]) < 0.05


def test_large_scores_stay_finite():
    with np.errstate(over="raise", invalid="raise"):
        output, weights = scaled_dot_product_attention(
            np.array([[1000.0]]), np.array([[1000.0], [-1000.0]]), np.eye(2)
        )
    assert np.allclose(weights, [[1, 0]])
    assert np.allclose(output, [[1, 0]])


def test_the_arrays_stay_as_they_were():
    q, k, v = _random(2)
    mask = np.zeros((3, 5))
    before = [a.copy() for a in (q, k, v, mask)]
    scaled_dot_product_attention(q, k, v, mask)
    assert all(np.array_equal(a, b) for a, b in zip((q, k, v, mask), before))
