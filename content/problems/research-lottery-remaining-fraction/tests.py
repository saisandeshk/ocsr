import numpy as np

from _load import load_solution

mod = load_solution(__file__)
prune, find_ticket = mod.prune, mod.find_ticket


def test_the_smallest_go_whatever_their_sign():
    w = np.array([0.5, -3.0, 0.1, -0.2])
    assert prune(w, np.ones(4), 0.5).tolist() == [1, 1, 0, 0]


def test_those_that_are_gone_do_not_count():
    w, mask = np.array([0.0, 5.0, 0.0, 1.0, 2.0, 3.0]), np.array([0.0, 1, 0, 1, 1, 1])
    assert prune(w, mask, 0.25).tolist() == [0, 1, 0, 0, 1, 1] and prune(
        w, mask, 0.5
    ).tolist() == [0, 1, 0, 0, 0, 1]


def test_equal_ones_go_in_their_order():
    assert prune(np.array([1.0, -1.0, 1.0, 1.0]), np.ones(4), 0.5).tolist() == [
        0,
        0,
        1,
        1,
    ]


def test_the_number_is_rounded():
    w = np.arange(1.0, 11.0)
    assert [
        int(prune(w, np.ones(10), s).sum()) for s in (0, 0.04, 0.06, 0.25, 0.35, 1)
    ] == [10, 10, 9, 8, 6, 0]


def test_nothing_that_is_passed_in_changes():
    w, mask = np.array([3.0, 1.0, 2.0]), np.ones(3)
    prune(w, mask, 0.4)
    assert mask.tolist() == [1, 1, 1] and w.tolist() == [3, 1, 2]


def test_every_round_begins_at_the_start():
    calls = []

    def train(w, mask):
        calls.append((w.copy(), mask.copy()))
        # Training turns the order of the sizes around.
        return mask / w

    start = np.array([1.0, 2.0, 4.0, 8.0])
    mask = find_ticket(start, train, 2, 0.25)
    assert mask.tolist() == [1, 1, 0, 0] and [m.sum() for _, m in calls] == [4, 3]
    assert all(np.array_equal(w, start) for w, _ in calls)


def test_the_size_after_training_decides_and_not_the_one_before():
    mask = find_ticket(
        np.array([9.0, 1.0]), lambda w, m: m * np.array([0.1, 5.0]), 1, 0.5
    )
    assert mask.tolist() == [0, 1]


def test_the_share_that_is_left_falls_by_the_same_factor():
    left = [
        int(find_ticket(np.linspace(1, 2, 1000), lambda w, m: w * m, r, 0.2).sum())
        for r in range(5)
    ]
    assert left == [1000, 800, 640, 512, 410]


def test_the_ticket_learns_and_most_new_starts_do_not():
    start = mod.new_start(1)
    mask = find_ticket(start, mod.train, 9, 0.25)
    assert mask.sum() < 20 and mod.loss(mod.train(start, mask)) < 0.02
    assert (
        np.median(
            [mod.loss(mod.train(mod.new_start(s), mask)) for s in range(100, 111)]
        )
        > 0.1
    )
