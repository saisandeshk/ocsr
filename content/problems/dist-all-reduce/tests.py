import numpy as np

from _load import load_solution

ring_all_reduce = load_solution(__file__).ring_all_reduce


def some(P, n, seed=0):
    return np.random.default_rng(seed).integers(-50, 50, size=(P, n))


def test_two_ranks_need_two_steps():
    got = ring_all_reduce(np.array([[1, 2], [10, 20]]))
    assert [g.tolist() for g in got] == [[[1, 22], [11, 20]], [[11, 22], [11, 22]]]


def test_everyone_ends_with_the_sum():
    for P, n in ((2, 6), (3, 12), (5, 5), (8, 16)):
        x = some(P, n, seed=P)
        got = ring_all_reduce(x)
        assert len(got) == 2 * (P - 1)
        assert np.array_equal(got[-1], np.tile(x.sum(axis=0), (P, 1)))


def test_after_the_first_phase_each_rank_has_one_finished_piece():
    P, c = 4, 3
    x = some(P, P * c, seed=1)
    held = ring_all_reduce(x)[P - 2].reshape(P, P, c)
    total = x.sum(axis=0).reshape(P, c)
    for r in range(P):
        assert np.array_equal(held[r, (r + 1) % P], total[(r + 1) % P])


def test_in_each_step_a_rank_gets_exactly_one_piece():
    P, c = 5, 2
    states = [np.arange(1, P * P * c + 1).reshape(P, P * c) ** 2]
    states += ring_all_reduce(states[0])
    for before, after in zip(states, states[1:]):
        changed = (before != after).reshape(P, P, c).any(axis=2)
        assert (changed.sum(axis=1) == 1).all() and (changed.sum(axis=0) == 1).all()


def test_the_first_step_adds_what_the_neighbor_held():
    x = some(4, 8, seed=2)
    first = ring_all_reduce(x)[0].reshape(4, 4, 2)
    pieces = x.reshape(4, 4, 2)
    for r in range(4):
        want = pieces[r].copy()
        want[(r - 1) % 4] += pieces[(r - 1) % 4, (r - 1) % 4]
        assert np.array_equal(first[r], want)


def test_all_ranks_get_the_same_bits():
    x = np.random.default_rng(3).normal(size=(6, 24))
    last = ring_all_reduce(x)[-1]
    assert np.allclose(last[0], x.sum(axis=0)) and (last == last[0]).all()


def test_a_single_rank_has_nothing_to_send():
    assert ring_all_reduce(np.array([[1.0, 2.0, 3.0]])) == []


def test_the_rows_are_left_and_the_states_are_their_own():
    x = some(3, 6, seed=4)
    before = x.copy()
    got = ring_all_reduce(x)
    kept = [g.copy() for g in got[1:]]
    got[0][:] = 0
    assert np.array_equal(x, before) and all(
        np.array_equal(a, b) for a, b in zip(got[1:], kept)
    )
