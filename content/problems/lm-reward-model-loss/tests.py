import numpy as np

from _load import load_solution

_module = load_solution(__file__)
reward_model_loss, reward_gradients = (
    _module.reward_model_loss,
    _module.reward_gradients,
)
preference_accuracy = _module.preference_accuracy


def test_equal_scores_cost_log_two():
    got = reward_model_loss(np.array([3.0, -1.0]), np.array([3.0, -1.0]))
    assert isinstance(got, float) and np.isclose(got, np.log(2))


def test_a_loss_by_hand():
    # sigmoid(log 3) = 3/4 and sigmoid(-log 3) = 1/4.
    got = reward_model_loss(np.array([np.log(3), 0.0]), np.array([0.0, np.log(3)]))
    assert np.isclose(got, (np.log(4 / 3) + np.log(4)) / 2)


def test_only_the_difference_matters():
    a, b = np.random.default_rng(0).normal(size=(2, 6))
    assert np.isclose(reward_model_loss(a + 7, b + 7), reward_model_loss(a, b))


def test_very_large_differences():
    a, b = np.array([5000.0, 0.0]), np.array([0.0, 5000.0])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.isclose(reward_model_loss(a, b), 2500)
        chosen, rejected = reward_gradients(a, b)
    assert np.allclose(chosen, [0, -0.5]) and np.allclose(rejected, [0, 0.5])


def test_the_gradients_by_finite_differences():
    a, b = 2 * np.random.default_rng(1).normal(size=(2, 5))
    for scores, grad in zip((a, b), reward_gradients(a, b)):
        assert grad.shape == (5,)
        for i in range(5):
            keep, values = scores[i], []
            for step in (1e-5, -1e-5):
                scores[i] = keep + step
                values.append(reward_model_loss(a, b))
            scores[i] = keep
            assert np.isclose(grad[i], (values[0] - values[1]) / 2e-5, atol=1e-8)


def test_a_pair_pulls_as_hard_as_the_model_was_surprised():
    # The probabilities of the wrong result are 1/4 and 3/4,
    # with a weight of 1/2 for each pair.
    chosen, rejected = reward_gradients(
        np.array([np.log(3), 0.0]), np.array([0.0, np.log(3)])
    )
    assert np.allclose(chosen, [-1 / 8, -3 / 8]) and np.allclose(
        rejected, [1 / 8, 3 / 8]
    )


def test_a_draw_is_not_a_win():
    got = preference_accuracy(np.array([1.0, 2, 3, 0]), np.array([0.0, 2, 4, -1]))
    assert isinstance(got, float) and got == 0.5


def test_the_scores_stay_as_they_were():
    a, b = np.random.default_rng(2).normal(size=(2, 4))
    before = a.copy(), b.copy()
    reward_model_loss(a, b), reward_gradients(a, b), preference_accuracy(a, b)
    assert np.array_equal(a, before[0]) and np.array_equal(b, before[1])
