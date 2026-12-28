import numpy as np

from _load import load_solution

mod = load_solution(__file__)
worker_rngs, shard = mod.worker_rngs, mod.shard


def draws(rngs):
    return [r.random(4).tolist() for r in rngs]


def test_every_worker_has_other_numbers():
    a = draws(worker_rngs(7, 6))
    assert len(a) == 6 and len({tuple(x) for x in a}) == 6 and worker_rngs(7, 0) == []


def test_the_same_seed_gives_the_same_list():
    assert draws(worker_rngs(3, 4)) == draws(worker_rngs(3, 4)) and draws(
        worker_rngs(3, 4)
    ) != draws(worker_rngs(4, 4))


def test_more_workers_do_not_change_the_first_ones():
    assert draws(worker_rngs(1, 2)) == draws(worker_rngs(1, 8))[:2]


def test_neighboring_seeds_share_no_worker():
    all_ = [tuple(x) for seed in range(5) for x in draws(worker_rngs(seed, 5))]
    assert len(set(all_)) == 25


def test_one_worker_does_not_disturb_another():
    a, b = worker_rngs(2, 2), worker_rngs(2, 2)
    a[0].random(1000)
    assert a[1].random() == b[1].random()


def test_every_example_is_loaded_once():
    for n, workers in ((10, 3), (12, 4), (2, 5), (1000, 7)):
        parts = [shard(9, 2, n, w, workers) for w in range(workers)]
        assert sorted(np.concatenate(parts).tolist()) == list(range(n))
        assert max(map(len, parts)) - min(map(len, parts)) <= 1 and len(
            parts[0]
        ) >= len(parts[-1])


def test_the_order_depends_on_seed_and_epoch_only():
    a = shard(1, 4, 50, 0, 1)
    assert a.tolist() == shard(1, 4, 50, 0, 1).tolist() != sorted(a.tolist())
    assert (
        a.tolist() != shard(1, 5, 50, 0, 1).tolist()
        and a.tolist() != shard(4, 1, 50, 0, 1).tolist()
    )
    assert a.tolist() == np.random.default_rng([1, 4]).permutation(50).tolist()


def test_the_places_are_dealt_out_in_turn():
    whole = shard(1, 4, 11, 0, 1)
    assert (
        shard(1, 4, 11, 1, 3).tolist() == whole[[1, 4, 7, 10]].tolist()
        and shard(1, 4, 11, 2, 3).tolist() == whole[[2, 5, 8]].tolist()
    )


def test_the_global_generator_is_left_alone():
    np.random.seed(0)
    before = np.random.get_state()[1].copy()
    draws(worker_rngs(0, 3))
    shard(0, 0, 20, 0, 2)
    assert np.array_equal(np.random.get_state()[1], before)
