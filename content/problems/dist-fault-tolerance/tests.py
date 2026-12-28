import random

import pytest
from _load import load_solution

_module = load_solution(__file__)
total_seconds = _module.total_seconds
best_interval = _module.best_interval


def by_seconds(work, interval, save, restart, uptimes):
    """The same, second by second, for whole numbers."""
    time = saved = done = since = saving = up = 0
    left = list(uptimes)
    while True:
        if saving:
            saving -= 1
            if saving == 0:
                saved, since = done, 0
        else:
            done, since = done + 1, since + 1
        time, up = time + 1, up + 1
        if done == work and not saving:
            return time
        if since == interval and not saving:
            if save:
                saving = save
            else:
                saved, since = done, 0
        if left and up == left[0]:
            left.pop(0)
            time, up, done, since, saving = time + restart, 0, saved, 0, 0


def test_without_failures_only_the_saves_are_added():
    # 100 seconds in pieces of 30: three saves between four pieces.
    assert total_seconds(100, 30, 4, 9, []) == 112


def test_no_save_when_the_work_is_done():
    assert total_seconds(90, 30, 4, 9, []) == 98
    assert total_seconds(20, 30, 4, 9, []) == 20


def test_a_failure_before_the_first_save_loses_everything():
    assert total_seconds(50, 30, 5, 10, [34]) == 34 + 10 + 55


def test_a_save_that_ends_with_the_failure_counts():
    assert total_seconds(50, 30, 5, 10, [35]) == 35 + 10 + 20


def test_the_work_can_end_with_the_failure():
    assert total_seconds(50, 30, 5, 10, [55, 1, 1]) == 55


def test_failures_that_come_after_the_end_do_not_matter():
    assert total_seconds(50, 30, 5, 10, [1000, 3]) == 55


def test_random_runs_against_a_clock():
    rng = random.Random(0)
    for _ in range(300):
        work, interval, save, restart = (
            rng.randint(1, 60),
            rng.randint(1, 20),
            rng.randint(0, 4),
            rng.randint(0, 7),
        )
        uptimes = [rng.randint(1, 40) for _ in range(rng.randint(0, 5))]
        got = total_seconds(work, interval, save, restart, uptimes)
        assert got == by_seconds(work, interval, save, restart, uptimes), (
            work,
            interval,
            save,
            restart,
            uptimes,
        )


def test_the_formula_for_the_best_interval():
    assert best_interval(2, 100) == pytest.approx(20.0)
    assert best_interval(60, 8 * 3600) == pytest.approx(1859, abs=1)


def test_the_best_interval_wins_on_average():
    rng = random.Random(1)
    runs = [[rng.expovariate(1 / 1000) for _ in range(60)] for _ in range(150)]
    best = best_interval(10, 1000)
    mean = {
        f: sum(total_seconds(20000, f * best, 10, 0, u) for u in runs)
        for f in (0.2, 1, 5)
    }
    assert mean[1] < 0.9 * mean[0.2] and mean[1] < 0.9 * mean[5]


def test_the_list_of_uptimes_is_left_as_it_was():
    uptimes = [5, 6]
    total_seconds(10, 3, 1, 1, uptimes)
    assert uptimes == [5, 6]
