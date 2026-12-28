import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
hand, jacobian, reach = mod.hand, mod.jacobian, mod.reach

L = np.array([2.0, 1.0, 0.5])


def test_a_stretched_arm_and_a_bent_one():
    assert hand(np.zeros(3), L) == pytest.approx([3.5, 0]) and hand(
        np.array([np.pi / 2, 0, 0]), L
    ) == pytest.approx([0, 3.5])
    # Up, then to the right, then to the right again.
    assert hand(np.array([np.pi / 2, -np.pi / 2, 0]), L) == pytest.approx([1.5, 2])


def test_each_joint_turns_all_behind_it():
    assert hand(np.array([0, np.pi / 2, np.pi / 2]), L) == pytest.approx([1.5, 1])


def test_the_jacobian_is_the_derivative():
    rng = np.random.default_rng(1)
    for n in (1, 2, 5):
        a, l = rng.uniform(-3, 3, n), rng.uniform(0.2, 2, n)
        J = jacobian(a, l)
        assert J.shape == (2, n)
        for j in range(n):
            e = 1e-6 * np.eye(n)[j]
            assert J[:, j] == pytest.approx(
                (hand(a + e, l) - hand(a - e, l)) / 2e-6, abs=1e-6
            )


def test_the_hand_gets_to_the_target():
    for target in ([1.0, 1.5], [-2.0, 0.3], [0.5, -1.8]):
        a = reach(np.array(target), np.array([0.3, 0.4, 0.2]), L, 300, 0.2)
        assert hand(a, L) == pytest.approx(target, abs=1e-6)


def test_one_step_by_the_formula():
    a, target = np.array([0.2, 0.5, -0.3]), np.array([1.0, 2.0])
    J, e = jacobian(a, L), target - hand(a, L)
    turn = J.T @ np.linalg.inv(J @ J.T + 0.25 * np.eye(2))
    # The way is longer than 0.5, and then it is a short one.
    assert reach(target, a, L, 1, 0.5) == pytest.approx(
        a + turn @ e * 0.5 / np.linalg.norm(e)
    )
    near = hand(a, L) + [0.1, -0.2]
    assert reach(near, a, L, 1, 0.5) == pytest.approx(a + turn @ [0.1, -0.2]) and reach(
        target, a, L, 0, 0.5
    ) == pytest.approx(a)


def test_a_target_out_of_reach_stretches_the_arm():
    a = reach(np.array([3.0, 4.0]) * 5, np.array([0.1, 0.5, 0.5]), L, 3000, 0.5)
    assert hand(a, L) == pytest.approx([2.1, 2.8], abs=0.01)


def test_a_stretched_arm_does_not_turn_wildly():
    # No joint can pull the hand toward a target on the line of the arm.
    a = reach(np.array([1.0, 0.001]), np.zeros(3), L, 1, 0.1)
    assert np.abs(a).max() < 0.01


def test_the_angles_that_are_passed_in_stay():
    a = np.array([0.1, 0.2, 0.3])
    reach(np.array([1.0, 1.0]), a, L, 5, 0.3)
    assert a.tolist() == [0.1, 0.2, 0.3]
