import time

import numpy as np
import pytest

from _load import load_solution

Priorities = load_solution(__file__).Priorities


def tree_of(values):
    tree = Priorities(len(values))
    for i, p in enumerate(values):
        tree.set(i, p)
    return tree


def test_the_tree_of_the_page():
    tree = tree_of([3.0, 1.0, 2.0, 4.0])
    assert tree.total == pytest.approx(10)
    assert [tree.find(x) for x in (0.0, 2.9, 3.0, 3.9, 4.0, 5.9, 6.0, 6.5, 9.99)] == [
        0,
        0,
        1,
        1,
        2,
        2,
        3,
        3,
        3,
    ]
    assert type(tree.find(1.0)) is int


def test_a_priority_can_be_changed():
    tree = tree_of([3.0, 1.0, 2.0, 4.0])
    tree.set(0, 0.5)
    tree.set(3, 0.0)
    assert tree.total == pytest.approx(3.5)
    assert [tree.find(x) for x in (0.4, 0.6, 1.4, 1.6, 3.4)] == [0, 1, 1, 2, 2]


def test_it_agrees_with_the_running_sum():
    rng = np.random.default_rng(0)
    values = rng.random(64) * (rng.random(64) < 0.6)
    tree = tree_of(values)
    for x in rng.random(500) * tree.total:
        assert tree.find(x) == np.searchsorted(np.cumsum(values), x, side="right")


def test_a_step_without_priority_is_never_found():
    for values in ([0.0, 2.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0], [0.1, 0.0, 0.2, 0.0]):
        tree, last = tree_of(values), max(i for i in range(4) if values[i])
        assert values[tree.find(0.0)] > 0
        for x in (tree.total, np.nextafter(tree.total, 100)):
            assert tree.find(x) == last


def test_steps_come_as_often_as_their_priority_says():
    tree = tree_of([1.0, 0.0, 6.0, 3.0])
    steps, _ = tree.sample(20_000, 0.5, np.random.default_rng(1))
    np.testing.assert_allclose(
        np.bincount(steps, minlength=4) / 20_000, [0.1, 0, 0.6, 0.3], atol=0.015
    )


def test_the_weights_by_hand():
    tree = tree_of([1.0, 0.0, 6.0, 3.0])
    steps, weights = tree.sample(200, 0.5, np.random.default_rng(2))
    # Three steps have a priority, so N is 3.
    want = {0: (3 * 0.1) ** -0.5, 2: (3 * 0.6) ** -0.5, 3: (3 * 0.3) ** -0.5}
    assert weights.shape == steps.shape == (200,)
    np.testing.assert_allclose(weights, [want[i] for i in steps])


def test_the_weights_bring_back_the_plain_mean():
    rng = np.random.default_rng(3)
    values, anything = rng.random(32) + 0.1, rng.normal(size=32)
    tree = tree_of(values)
    steps, weights = tree.sample(60_000, 1.0, rng)
    assert np.mean(weights * anything[steps]) == pytest.approx(
        anything.mean(), abs=0.02
    )
    assert np.allclose(tree.sample(10, 0.0, rng)[1], 1.0)


def test_the_number_of_steps_in_use_is_kept_right():
    tree = tree_of([1.0, 1.0, 1.0, 1.0])
    tree.set(1, 0.0)
    tree.set(1, 0.0)
    tree.set(2, 5.0)
    steps, weights = tree.sample(100, 1.0, np.random.default_rng(4))
    np.testing.assert_allclose(weights, [7 / 3 / {0: 1, 2: 5, 3: 1}[i] for i in steps])


def test_the_random_numbers_decide_the_steps():
    tree = tree_of(np.arange(1.0, 9.0))
    steps, _ = tree.sample(50, 0.4, np.random.default_rng(5))
    assert steps.tolist() == [
        tree.find(x * 36.0) for x in np.random.default_rng(5).random(50)
    ]


def test_many_changes_leave_the_sum_right_and_are_fast():
    size, rng = 2**17, np.random.default_rng(6)
    tree, start = Priorities(size), time.thread_time()
    values = np.zeros(size)
    for i, p in zip(
        rng.integers(size, size=20_000).tolist(),
        (10.0 ** rng.uniform(-8, 6, 20_000)).tolist(),
    ):
        tree.set(i, p)
        values[i] = p
    for x in (rng.random(2000) * tree.total).tolist():
        tree.find(x)
    assert time.thread_time() - start < 2.0
    for i in np.flatnonzero(values > 1e-3).tolist():
        tree.set(i, 0.0)
        values[i] = 0.0
    assert tree.total == pytest.approx(values.sum(), rel=1e-9)
