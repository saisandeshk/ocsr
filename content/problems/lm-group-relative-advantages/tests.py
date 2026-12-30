import numpy as np

from _load import load_solution

_module = load_solution(__file__)
group_advantages, clipped_surrogate_loss = (
    _module.group_advantages,
    _module.clipped_surrogate_loss,
)
grpo_loss = _module.grpo_loss


def _loss(ratio, advantage, clip_eps=0.2):
    return clipped_surrogate_loss(np.array([ratio]), np.array([advantage]), clip_eps)


def test_a_group_by_hand():
    # Mean 3 and spread 2 in the first row.
    # In the second, one of four is right: mean 1/4, spread sqrt(3) / 4.
    got = group_advantages(np.array([[1.0, 5, 1, 5], [0, 0, 1, 0]]), eps=0)
    a = 1 / np.sqrt(3)
    assert np.allclose(got, [[-1, 1, -1, 1], [-a, -a, 3 * a, -a]])


def test_eps_is_added_to_the_spread():
    # The distances from the mean are 1, and so is the spread: 1 / (1 + 1).
    got = group_advantages(np.array([[0.0, 2.0]]), eps=1.0)
    assert np.allclose(got, [[-0.5, 0.5]])


def test_equal_points_teach_nothing():
    with np.errstate(invalid="raise", divide="raise"):
        got = group_advantages(np.array([[1.0, 1, 1], [0, 0, 0], [0, 1, 2]]))
    assert np.all(got[:2] == 0)
    assert np.all(got[2] != [0, 1, 0])


def test_each_question_is_compared_with_itself():
    # Square on purpose: a mean over the wrong axis would fit as well.
    rewards = np.random.default_rng(0).normal(size=(4, 4))
    before = group_advantages(rewards)
    assert np.allclose(before.mean(axis=1), 0) and np.allclose(
        before.std(axis=1), 1, atol=1e-4
    )
    rewards[1] = rewards[1] * 50 + 1000
    assert np.allclose(group_advantages(rewards), before, atol=1e-4)


def test_near_the_old_model_nothing_is_clipped():
    ratio, advantage = np.array([0.9, 1.0, 1.15, 0.85]), np.array([1.0, -2, 0.5, -0.3])
    got = clipped_surrogate_loss(ratio, advantage, 0.2)
    assert isinstance(got, float) and np.isclose(got, -(ratio * advantage).mean())


def test_a_good_answer_earns_only_up_to_the_clip():
    assert np.isclose(_loss(1.5, 2.0), -2.4)
    assert np.isclose(_loss(9.0, 2.0), -2.4)
    assert np.isclose(_loss(0.5, 2.0), -1.0)


def test_a_bad_answer_that_became_likely_costs_everything():
    assert np.isclose(_loss(1.5, -2.0), 3.0)
    assert np.isclose(_loss(0.5, -2.0), 1.6)


def test_the_whole_loss_by_hand():
    # The advantages are -1 and 1.
    # The bad answer is half as likely (clipped at 0.8), the good one 1.1 times.
    logp_old = np.array([[-700.0, -900.0]])
    logp_new = logp_old + np.log([[0.5, 1.1]])
    got = grpo_loss(logp_new, logp_old, np.array([[0.0, 1.0]]), 0.2)
    assert np.isclose(got, -(-0.8 + 1.1) / 2, atol=1e-5)


def test_a_step_towards_the_right_answers_lowers_the_loss():
    rewards = np.array([[1.0, 0, 0], [0, 1, 1]])
    old = np.full((2, 3), -5.0)
    direction = 0.05 * (2 * rewards - 1)
    here, there, away = (
        grpo_loss(old + s * direction, old, rewards, 0.2) for s in (0, 1, -1)
    )
    assert abs(here) < 1e-9 and there < here < away


def test_the_arrays_stay_as_they_were():
    arrays = list(np.random.default_rng(1).normal(size=(3, 2, 4)))
    before = [a.copy() for a in arrays]
    grpo_loss(*arrays, 0.2)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
