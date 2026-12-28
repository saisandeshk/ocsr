import tracemalloc

import numpy as np

from _load import load_solution

flash_attention = load_solution(__file__).flash_attention
attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def _random(*batch, T_q=5, T_k=7, d_k=4, d_v=3, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=(*batch, *shape))
        for shape in ((T_q, d_k), (T_k, d_k), (T_k, d_v))
    ]


def test_two_blocks_of_one_key_by_hand():
    # d_k is 1. The scores are 0 and log 3, so the weights are 1/4 and 3/4,
    # and the maximum grows on the way.
    got = flash_attention(
        np.array([[1.0]]), np.array([[0.0], [np.log(3)]]), np.array([[4.0], [8.0]]), 1
    )
    assert np.allclose(got, [[7]])


def test_the_maximum_may_also_come_first():
    got = flash_attention(
        np.array([[1.0]]), np.array([[np.log(3)], [0.0]]), np.array([[8.0], [4.0]]), 1
    )
    assert np.allclose(got, [[7]])


def test_every_size_of_a_block_gives_the_same():
    q, k, v = _random()
    want, _ = attention(q, k, v)
    for block_size in (1, 2, 3, 6, 7, 100):
        assert np.allclose(flash_attention(q, k, v, block_size), want)


def test_a_batch_with_heads():
    q, k, v = _random(2, 3, seed=1)
    got = flash_attention(q, k, v, 3)
    assert got.shape == (2, 3, 5, 3)
    assert np.allclose(got, attention(q, k, v)[0])


def test_a_causal_mask():
    q, k, v = _random(T_q=7, seed=2)
    mask = np.triu(np.full((7, 7), -np.inf), k=1)
    for block_size in (1, 2, 5):
        assert np.allclose(
            flash_attention(q, k, v, block_size, mask), attention(q, k, v, mask)[0]
        )


def test_a_window_hides_the_first_blocks_from_late_queries():
    q, k, v = _random(T_q=7, seed=3)
    distance = np.arange(7)[:, None] - np.arange(7)
    mask = np.where((distance >= 0) & (distance < 2), 0, -np.inf)
    with np.errstate(invalid="raise"):
        for block_size in (1, 2, 3):
            assert np.allclose(
                flash_attention(q, k, v, block_size, mask), attention(q, k, v, mask)[0]
            )


def test_scores_that_are_large_and_far_apart():
    # Block by block the scores are -2000, 1000 and 999. Only the last two count.
    k = np.array([[-2000.0], [1000.0], [999.0]])
    with np.errstate(over="raise", invalid="raise"):
        got = flash_attention(np.array([[1.0]]), k, np.eye(3), 1)
    p = 1 / (1 + np.exp(-1))
    assert np.allclose(got, [[0, p, 1 - p]])


def test_all_scores_far_below_zero():
    # With a fixed 0 instead of the largest score, all exponentials would be 0.
    # The second query has large scores with the same keys,
    # so each query needs a maximum of its own.
    q, k = np.array([[1.0], [-1.0]]), np.array([[-1000.0], [-1000.0]])
    assert np.allclose(flash_attention(q, k, np.array([[2.0], [4.0]]), 1), [[3], [3]])


def test_it_never_holds_all_weights():
    q, k, v = _random(T_q=1500, T_k=1500, d_v=4, seed=4)
    all_weights = 1500 * 1500 * 8
    tracemalloc.start()
    flash_attention(q, k, v, 50)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < all_weights / 4, (
        f"{peak / all_weights:.0%} of the memory for all weights was in use"
    )


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=5), np.zeros((5, 7))]
    before = [a.copy() for a in arrays]
    q, k, v, mask = arrays
    flash_attention(q, k, v, 2, mask)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
