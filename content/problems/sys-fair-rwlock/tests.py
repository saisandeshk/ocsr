import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Lock, waits = mod.Lock, mod.waits
BOTH = pytest.mark.parametrize("policy", ["readers", "fair"])


@BOTH
def test_readers_share_and_a_writer_is_alone(policy):
    lock = Lock(policy)
    assert lock.arrive(1, "read") == [1]
    assert lock.arrive(2, "read") == [2]
    assert lock.arrive(3, "write") == []
    assert lock.leave(1) == []
    assert lock.leave(2) == [3]
    assert lock.arrive(4, "write") == lock.arrive(5, "read") == []


def test_with_readers_first_a_reader_passes_the_waiting_writer():
    lock = Lock("readers")
    lock.arrive(1, "read")
    lock.arrive(2, "write")
    assert lock.arrive(3, "read") == [3]
    assert lock.leave(1) == []
    assert lock.leave(3) == [2]


def test_with_fairness_a_reader_waits_behind_the_writer():
    lock = Lock("fair")
    lock.arrive(1, "read")
    lock.arrive(2, "write")
    assert lock.arrive(3, "read") == []
    assert lock.leave(1) == [2]
    assert lock.leave(2) == [3]


def test_a_leaving_writer_lets_in_whom_the_policy_says():
    line = [
        (1, "read"),
        (2, "read"),
        (3, "write"),
        (4, "read"),
        (5, "write"),
        (6, "read"),
    ]
    for policy, groups in (
        ("readers", [[1, 2, 4, 6], [3], [5]]),
        ("fair", [[1, 2], [3], [4], [5], [6]]),
    ):
        lock = Lock(policy)
        assert lock.arrive(0, "write") == [0]
        assert all(lock.arrive(who, kind) == [] for who, kind in line)
        inside = [0]
        for group in groups:
            entered = [lock.leave(who) for who in inside]
            assert entered[:-1] == [[]] * (len(inside) - 1)
            assert entered[-1] == group
            inside = group


@BOTH
def test_a_thread_can_come_again(policy):
    lock = Lock(policy)
    for kind in ("read", "write", "read"):
        assert lock.arrive(7, kind) == [7]
        assert lock.leave(7) == []


def test_waits_of_a_short_scene_by_hand():
    requests = [
        (0, "read", 10),
        (2, "write", 5),
        (4, "read", 10),
        (3, "write", 1),
        (5, "read", 3),
    ]
    assert waits(requests, "readers") == [0, 12, 0, 16, 0]
    assert waits(requests, "fair") == [0, 8, 12, 12, 11]
    assert waits([], "fair") == []


@BOTH
def test_leaving_comes_before_arriving_at_the_same_time(policy):
    assert waits([(0, "write", 5), (5, "write", 5), (10, "read", 1)], policy) == [
        0,
        0,
        0,
    ]
    assert waits([(3, "write", 5), (3, "write", 5), (3, "read", 1)], policy)[0] == 0


def test_only_one_policy_lets_the_writer_starve():
    requests = [(6 * i, "read", 10) for i in range(500)] + [(15, "write", 5)]
    assert waits(requests, "readers")[-1] == 6 * 499 + 10 - 15
    fair = waits(requests, "fair")
    assert fair[-1] == 22 - 15
    assert max(fair[:-1]) == 27 - 18


@BOTH
def test_random_scenes_keep_the_rules_and_leave_no_gap(policy):
    rng = random.Random(7)
    for _ in range(50):
        n = 30
        kinds = [rng.choice(["read", "read", "write"]) for _ in range(n)]
        requests = [(rng.randrange(80), kind, rng.randint(1, 9)) for kind in kinds]
        times = waits(requests, policy)
        start = [r[0] + w for r, w in zip(requests, times)]
        end = [s + r[2] for s, r in zip(start, requests)]
        inside = [
            [i for i in range(n) if start[i] <= t < end[i]] for t in range(max(end))
        ]
        for t, group in enumerate(inside):
            assert len(group) <= 1 or all(kinds[i] == "read" for i in group)
            waiting = [i for i in range(n) if requests[i][0] <= t < start[i]]
            assert group or not waiting
            if policy == "readers" and all(kinds[i] == "read" for i in group):
                assert all(kinds[i] == "write" for i in waiting)
        if policy == "fair":
            order = sorted(range(n), key=lambda i: (requests[i][0], i))
            assert [start[i] for i in order] == sorted(start)
