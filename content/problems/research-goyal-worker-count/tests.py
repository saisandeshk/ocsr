import numpy as np

from _load import load_solution

_module = load_solution(__file__)
workers_needed, worker_batches = _module.workers_needed, _module.worker_batches


def order(n, epoch, seed):
    return np.random.default_rng([seed, epoch]).permutation(n)


def together(n, batch, per_worker, epoch=0, seed=0):
    """For each step, what all workers read, one after the other."""
    parts = [
        worker_batches(n, batch, per_worker, w, epoch, seed)
        for w in range(workers_needed(batch, per_worker))
    ]
    return [np.concatenate(step) for step in zip(*parts, strict=True)]


def test_the_number_of_workers_is_rounded_up():
    assert (
        workers_needed(8192, 32) == 256
        and workers_needed(10, 3) == 4
        and workers_needed(3, 10) == 1
    )
    assert type(workers_needed(10, 3)) is int
    assert workers_needed(10**17 + 1, 10) == 10**16 + 1


def test_a_single_worker_reads_whole_batches():
    got, want = worker_batches(10, 4, 4, 0, epoch=2, seed=7), order(10, 2, 7)
    assert [g.tolist() for g in got] == [want[:4].tolist(), want[4:8].tolist()]


def test_each_worker_takes_its_own_part_of_every_step():
    got, want = worker_batches(24, 12, 4, 1, epoch=0, seed=3), order(24, 0, 3)
    assert [g.tolist() for g in got] == [want[4:8].tolist(), want[16:20].tolist()]


def test_all_workers_together_are_one_large_machine():
    for n, batch, per_worker in ((40, 8, 2), (41, 8, 3), (100, 30, 7), (16, 16, 5)):
        want = order(n, 0, 0)
        got = together(n, batch, per_worker)
        assert len(got) == n // batch
        assert all(
            np.array_equal(g, want[s * batch : (s + 1) * batch])
            for s, g in enumerate(got)
        )


def test_the_last_worker_may_have_less():
    sizes = [
        [len(rows) for rows in worker_batches(20, 8, 3, w, 0, 0)] for w in range(3)
    ]
    assert sizes == [[3, 3], [3, 3], [2, 2]]


def test_another_division_of_the_work_reads_the_same_rows():
    for a, b in zip(together(200, 64, 32), together(200, 64, 8), strict=True):
        assert np.array_equal(a, b)


def test_no_row_comes_twice_and_each_epoch_differs():
    first, second = (np.concatenate(together(96, 32, 8, epoch=e)) for e in (0, 1))
    assert sorted(first) == sorted(second) == list(range(96)) and not np.array_equal(
        first, second
    )


def test_too_few_rows_make_no_step():
    assert (
        worker_batches(7, 8, 4, 0, 0, 0) == []
        and len(worker_batches(8, 8, 4, 1, 0, 0)) == 1
    )
