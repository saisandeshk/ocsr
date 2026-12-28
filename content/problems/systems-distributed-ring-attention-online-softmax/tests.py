import numpy as np

from _load import load_solution

_module = load_solution(__file__)
block_at = _module.block_at
ring_attention = _module.ring_attention


def attention(Q, K, V):
    """All at once, row by row."""
    out = []
    for q in Q:
        s = K @ q / np.sqrt(len(q))
        w = np.exp(s - s.max())
        out.append(w @ V / w.sum())
    return np.array(out)


def some(sizes, d=4, d_v=3, seed=0):
    rng = np.random.default_rng(seed)
    return [[rng.normal(size=(n, k)) for n in sizes] for k in (d, d, d_v)]


def test_everyone_begins_with_its_own_block():
    assert [block_at(r, 0, 5) for r in range(5)] == [0, 1, 2, 3, 4]


def test_a_block_moves_to_the_next_gpu():
    for P in (2, 3, 7):
        for step in range(P - 1):
            for rank in range(P):
                assert block_at((rank + 1) % P, step + 1, P) == block_at(rank, step, P)


def test_every_gpu_sees_every_block_once():
    for P in (1, 4, 6):
        for rank in range(P):
            assert sorted(block_at(rank, step, P) for step in range(P)) == list(
                range(P)
            )


def test_no_block_is_in_two_places():
    assert all(
        len({block_at(rank, step, 6) for rank in range(6)}) == 6 for step in range(6)
    )


def test_two_gpus_by_hand():
    # Scores 0 for all keys, so each query gets the mean of all values.
    Qs, Ks = [np.zeros((1, 2)), np.zeros((2, 2))], [np.ones((1, 2)), np.ones((3, 2))]
    out = ring_attention(Qs, Ks, [np.array([[8.0]]), np.array([[0.0], [0.0], [4.0]])])
    assert np.allclose(out[0], [[3.0]]) and np.allclose(out[1], [[3.0], [3.0]])


def test_it_is_attention_over_the_whole_text():
    for P in (1, 2, 5):
        Qs, Ks, Vs = some([3] * P, seed=P)
        out = ring_attention(Qs, Ks, Vs)
        assert np.allclose(
            np.vstack(out), attention(np.vstack(Qs), np.vstack(Ks), np.vstack(Vs))
        )


def test_blocks_of_different_lengths():
    sizes = [1, 5, 2, 4]
    Qs, Ks, Vs = some(sizes, seed=9)
    out = ring_attention(Qs, Ks, Vs)
    assert [o.shape for o in out] == [(n, 3) for n in sizes]
    assert np.allclose(
        np.vstack(out), attention(np.vstack(Qs), np.vstack(Ks), np.vstack(Vs))
    )


def test_large_scores_on_one_gpu_only():
    Qs, Ks, Vs = some([2, 2, 2], seed=4)
    Ks[1] = Ks[1] * 1000
    with np.errstate(over="raise", invalid="raise"):
        out = ring_attention(Qs, Ks, Vs)
    assert np.allclose(
        np.vstack(out), attention(np.vstack(Qs), np.vstack(Ks), np.vstack(Vs))
    )


def test_nothing_that_was_passed_in_is_changed():
    given = some([2, 3], seed=5)
    before = [[a.copy() for a in part] for part in given]
    ring_attention(*given)
    assert all(
        np.array_equal(a, b) for p, q in zip(given, before) for a, b in zip(p, q)
    )
