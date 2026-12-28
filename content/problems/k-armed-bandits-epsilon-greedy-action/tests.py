import numpy as np

from _load import load_solution

mod = load_solution(__file__)
probabilities, action = mod.epsilon_greedy_probabilities, mod.epsilon_greedy_action


def test_without_exploring_only_the_best_is_chosen():
    assert np.allclose(probabilities(np.array([1.0, 5.0, 3.0]), 0.0), [0, 1, 0])


def test_only_exploring_treats_all_alike():
    assert np.allclose(probabilities(np.array([1.0, 5.0, 3.0, 0.0, 9.0]), 1.0), 0.2)


def test_the_best_is_also_hit_by_exploring():
    assert np.allclose(probabilities(np.array([-3.0, -1.0]), 0.3), [0.15, 0.85])


def test_equal_arms_share_the_best_place():
    assert np.allclose(probabilities(np.zeros(4), 0.1), 0.25)
    assert np.allclose(
        probabilities(np.array([2.0, 0.0, 2.0, 2.0, 1.0]), 0.5),
        [4 / 15, 0.1, 4 / 15, 4 / 15, 0.1],
    )


def test_the_probabilities_add_up_to_one():
    rng = np.random.default_rng(3)
    for _ in range(50):
        q = rng.integers(0, 4, size=rng.integers(1, 9)) / 4
        p = probabilities(q, rng.random())
        assert p.shape == q.shape and np.isclose(p.sum(), 1)


def test_the_answer_is_an_arm_with_its_probability():
    q = np.array([0.2, 0.9, 0.4])
    rng = np.random.default_rng(0)
    for _ in range(60):
        arm, p = action(q, 0.6, rng)
        assert isinstance(arm, int) and isinstance(p, float)
        assert np.isclose(p, [0.2, 0.6, 0.2][arm])


def test_the_arms_come_as_often_as_they_should():
    q = np.array([0.5, 0.1, 0.5, 0.3])
    rng = np.random.default_rng(7)
    seen = (
        np.bincount([action(q, 0.4, rng)[0] for _ in range(8000)], minlength=4) / 8000
    )
    assert np.allclose(seen, [0.4, 0.1, 0.4, 0.1], atol=0.02)


def test_the_log_can_value_an_arm_that_is_rarely_shown():
    q, truth = np.array([0.5, 0.45, 0.2]), np.array([0.3, 0.6, 0.1])
    rng = np.random.default_rng(5)
    total = 0.0
    for _ in range(20000):
        arm, p = action(q, 0.3, rng)
        total += truth[arm] / p if arm == 1 else 0.0
    assert abs(total / 20000 - 0.6) < 0.05


def test_the_same_seed_gives_the_same_choices():
    q = np.array([0.5, 0.1, 0.5, 0.3])
    a, b = (
        [action(q, 0.5, rng) for _ in range(20)]
        for rng in (np.random.default_rng(1), np.random.default_rng(1))
    )
    assert a == b


def test_the_values_are_not_changed():
    q = np.array([0.5, 0.1])
    action(q, 0.5, np.random.default_rng(1))
    assert np.array_equal(q, [0.5, 0.1])
