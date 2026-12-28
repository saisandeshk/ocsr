import math
import random
import time

from _load import load_solution

epoch = load_solution(__file__).epoch


def by_the_clock(loads, step, workers, ahead):
    """The same with whole numbers, second by second."""
    team, ready, taken = [], set(), 0
    begun, busy_until, now, waited = 0, 0, 0, 0
    while taken < len(loads) or now < busy_until:
        for job in [j for j in team if j[0] == now]:
            team.remove(job)
            ready.add(job[1])
        moved = True
        while moved:
            moved = False
            if taken in ready and now >= busy_until and taken < len(loads):
                busy_until, taken, moved = now + step, taken + 1, True
            while begun < len(loads) and len(team) < workers and begun < taken + ahead:
                team.append((now + loads[begun], begun))
                begun, moved = begun + 1, True
        waited += now >= busy_until and taken < len(loads)
        now += 1
    return now, waited


def test_one_worker_and_one_batch_ahead():
    # Loaded at 3, 6 and 9: the second one begins when the first one is taken.
    assert epoch([3, 3, 3], 1, 1, 1) == (10, 7)


def test_a_fast_loader_waits_for_the_gpu():
    # Ready at 1, the steps end at 5, 9 and 13. Only the first batch is waited for.
    assert epoch([1, 1, 1], 4, 1, 1) == (13, 1)


def test_two_workers_load_side_by_side():
    assert epoch([4, 4, 4, 4], 1, 2, 2) == (10, 6)


def test_workers_beyond_the_batches_ahead_bring_nothing():
    assert epoch([5, 5, 5, 5], 1, 4, 1) == epoch([5, 5, 5, 5], 1, 1, 1)


def test_the_order_is_kept_behind_a_slow_batch():
    # The first batch takes 10.
    # The others are ready long before and have to wait for it.
    assert epoch([10, 1, 1], 1, 3, 3) == (13, 10)


def test_a_stock_bridges_a_slow_batch():
    loads = [2] * 20 + [40] + [2] * 20
    assert epoch(loads, 5, 2, 12)[1] == 2
    assert epoch(loads, 5, 2, 2)[1] > 20


def test_without_batches_nothing_happens():
    assert epoch([], 0.1, 2, 2) == (0, 0)


def test_random_runs_agree_with_a_clock():
    rng = random.Random(0)
    for _ in range(150):
        loads = [rng.randint(1, 9) for _ in range(rng.randint(1, 15))]
        step, workers, ahead = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 6)
        assert epoch(loads, step, workers, ahead) == by_the_clock(
            loads, step, workers, ahead
        )


def test_a_long_epoch_is_simulated_quickly():
    start = time.thread_time()
    total, waited = epoch([0.3] * 100_000, 0.1, 4, 8)
    assert math.isclose(total, 10_000.3, rel_tol=1e-6) and math.isclose(
        waited, 0.3, abs_tol=1e-3
    )
    assert time.thread_time() - start < 2
