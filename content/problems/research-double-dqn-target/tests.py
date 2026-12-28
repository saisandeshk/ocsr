import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
double_targets, gap = mod.double_targets, mod.gap

NET = np.array([[1.0, 5.0, 2.0], [9.0, 0.0, 3.0]])
FROZEN = np.array([[8.0, 2.0, 4.0], [6.0, 7.0, 1.0]])


def test_the_net_chooses_and_the_copy_judges():
    # Row 1 chooses action 1, worth 2 to the copy. Row 2 chooses action 0, worth 6.
    got = double_targets(np.array([1.0, 0.0]), np.zeros(2), NET, FROZEN, 0.5)
    np.testing.assert_allclose(got, [2.0, 3.0])


def test_at_the_end_only_the_reward_counts():
    got = double_targets(np.array([1.0, -4.0]), np.array([0.0, 1.0]), NET, FROZEN, 0.5)
    np.testing.assert_allclose(got, [2.0, -4.0])


def test_the_first_of_equal_actions_is_chosen():
    got = double_targets(
        np.zeros(1),
        np.zeros(1),
        np.array([[0.0, 3.0, 3.0]]),
        np.array([[1.0, 2.0, 7.0]]),
        1.0,
    )
    np.testing.assert_allclose(got, [2.0])


def test_the_gap_by_hand():
    # 8 - 2 and 7 - 6.
    got = gap(NET, FROZEN)
    assert type(got) is float and got == pytest.approx(3.5)


def test_the_same_network_twice_has_no_gap():
    q = np.random.default_rng(0).normal(size=(50, 6))
    assert gap(q, q) == 0
    np.testing.assert_allclose(
        double_targets(np.zeros(50), np.zeros(50), q, q, 0.9), 0.9 * q.max(axis=1)
    )


def test_a_large_batch_against_a_plain_loop():
    rng = np.random.default_rng(1)
    r, done = rng.normal(size=40), (rng.random(40) < 0.4) * 1.0
    net, frozen = rng.normal(size=(2, 40, 7))
    want = []
    for i in range(40):
        best = max(range(7), key=lambda b: net[i][b])
        want.append(r[i] if done[i] else r[i] + 0.97 * frozen[i][best])
    np.testing.assert_allclose(double_targets(r, done, net, frozen, 0.97), want)


def test_independent_errors_cancel_and_the_maximum_does_not():
    net, frozen = np.random.default_rng(2).normal(size=(2, 20_000, 10))
    zero = np.zeros(20_000)
    assert abs(double_targets(zero, zero, net, frozen, 1.0).mean()) < 0.03
    assert abs(gap(net, frozen) - 1.54) < 0.04


def test_both_arrays_stay_as_they_were():
    net, frozen = NET.copy(), FROZEN.copy()
    double_targets(np.zeros(2), np.zeros(2), net, frozen, 1.0)
    gap(net, frozen)
    np.testing.assert_array_equal(net, NET)
    np.testing.assert_array_equal(frozen, FROZEN)
