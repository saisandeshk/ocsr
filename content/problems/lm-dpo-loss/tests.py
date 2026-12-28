import numpy as np

from _load import load_solution

_module = load_solution(__file__)
dpo_implicit_reward, dpo_loss = _module.dpo_implicit_reward, _module.dpo_loss
dpo_gradients = _module.dpo_gradients


def _random(N=5, seed=0):
    """pi_chosen, pi_rejected, ref_chosen, ref_rejected."""
    return list(np.random.default_rng(seed).uniform(-20, -5, size=(4, N)))


def test_a_reward_is_a_change():
    got = dpo_implicit_reward(np.array([-8.0, -5.0]), np.array([-10.0, -4.0]), 0.5)
    assert np.allclose(got, [1, -0.5])


def test_the_loss_starts_at_log_two():
    _, _, ref_chosen, ref_rejected = _random()
    got = dpo_loss(ref_chosen, ref_rejected, ref_chosen, ref_rejected, 0.1)
    assert isinstance(got, float) and np.isclose(got, np.log(2))


def test_a_loss_by_hand():
    # The rewards are 1/2 * 2 log 3 = log 3 and 1/2 * 0 = 0,
    # and -log sigmoid(log 3) = log(4/3).
    got = dpo_loss(
        np.array([2 * np.log(3) - 9]),
        np.array([-4.0]),
        np.array([-9.0]),
        np.array([-4.0]),
        0.5,
    )
    assert np.isclose(got, np.log(4 / 3))


def test_the_formula_for_many_pairs():
    pc, pr, rc, rr = _random(seed=1)
    d = 0.3 * ((pc - rc) - (pr - rr))
    assert np.isclose(dpo_loss(pc, pr, rc, rr, 0.3), np.mean(np.log(1 + np.exp(-d))))


def test_the_gradients_by_finite_differences():
    arrays = _random(seed=2)
    grads = dpo_gradients(*arrays, 0.3)
    for scores, grad in zip(arrays[:2], grads):
        assert grad.shape == (5,)
        for i in range(5):
            keep, values = scores[i], []
            for step in (1e-5, -1e-5):
                scores[i] = keep + step
                values.append(dpo_loss(*arrays, 0.3))
            scores[i] = keep
            assert np.isclose(grad[i], (values[0] - values[1]) / 2e-5, atol=1e-8)


def test_a_shift_of_both_models_is_invisible():
    # That is why the factor Z of a question does not matter.
    pc, pr, rc, rr = _random(seed=3)
    want = dpo_loss(pc, pr, rc, rr, 0.2)
    assert np.isclose(dpo_loss(pc + 4, pr + 4, rc, rr, 0.2), want)
    assert np.isclose(dpo_loss(pc, pr, rc - 3, rr - 3, 0.2), want)


def test_training_with_these_gradients_moves_the_answers_apart():
    ref_c, ref_r = np.array([-30.0, -8.0]), np.array([-12.0, -9.0])
    pi_c, pi_r = ref_c.copy(), ref_r.copy()
    for _ in range(300):
        grad_c, grad_r = dpo_gradients(pi_c, pi_r, ref_c, ref_r, 0.5)
        pi_c, pi_r = pi_c - grad_c, pi_r - grad_r
    assert np.all(pi_c > ref_c) and np.all(pi_r < ref_r)
    assert dpo_loss(pi_c, pi_r, ref_c, ref_r, 0.5) < 0.05


def test_large_differences_and_unchanged_inputs():
    arrays = [np.array([v]) for v in (5000.0, -5000.0, 0.0, 0.0)]
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert dpo_loss(*arrays, 1.0) == 0
        assert np.isclose(
            dpo_loss(arrays[1], arrays[0], arrays[2], arrays[3], 1.0), 10_000
        )
        dpo_gradients(*arrays, 1.0)
    assert [a[0] for a in arrays] == [5000, -5000, 0, 0]
