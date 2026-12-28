import numpy as np

from _load import load_solution

_module = load_solution(__file__)
nll, gradient = _module.reward_model_nll, _module.reward_model_nll_gradient


def test_votes_by_hand():
    # sigmoid(log 3) = 3/4.
    assert np.isclose(nll(1, np.log(3), 0.0), np.log(4 / 3))
    assert np.isclose(nll(0, np.log(3), 0.0), np.log(4))
    assert isinstance(nll(1, 1.0, 0.0), float) and isinstance(
        gradient(1, 1.0, 0.0), float
    )


def test_a_draw_asks_for_equal_rewards():
    assert np.isclose(nll(0.5, 2.0, 2.0), np.log(2))
    assert np.isclose(gradient(0.5, 2.0, 2.0), 0)
    assert np.isclose(nll(0.5, np.log(3), 0.0), 0.5 * np.log(4 / 3) + 0.5 * np.log(4))


def test_noise_by_hand():
    # 0.8 * 3/4 + 0.1 = 0.7, and the other one has 0.3.
    assert np.isclose(nll(1, np.log(3), 0.0, noise=0.2), -np.log(0.7))
    assert np.isclose(nll(0, np.log(3), 0.0, noise=0.2), -np.log(0.3))


def test_a_whole_array_of_votes():
    rng = np.random.default_rng(0)
    y, a, b = rng.choice([0, 0.5, 1], size=8), *rng.normal(size=(2, 8))
    p = 0.9 / (1 + np.exp(b - a)) + 0.05
    assert np.allclose(nll(y, a, b, 0.1), -y * np.log(p) - (1 - y) * np.log(1 - p))


def test_the_gradient_by_finite_differences():
    a = np.linspace(-6, 6, 13)
    for noise in (0.0, 0.1, 0.5):
        for y in (0, 0.5, 1):
            want = (nll(y, a + 1e-5, 0.3, noise) - nll(y, a - 1e-5, 0.3, noise)) / 2e-5
            assert np.allclose(gradient(y, a, 0.3, noise), want, atol=1e-8)


def test_without_noise_an_extreme_contradiction_is_exact():
    with np.errstate(all="raise", under="ignore"):
        assert np.isclose(nll(1, 0.0, 1000.0), 1000) and np.isclose(
            nll(0, 5000.0, 0.0), 5000
        )
        assert np.isclose(gradient(1, 0.0, 1000.0), -1) and np.isclose(
            gradient(0, 5000.0, 0.0), 1
        )
        assert np.isclose(nll(1, 1000.0, 0.0), 0) and np.isclose(
            gradient(1, 1000.0, 0.0), 0
        )


def test_with_noise_the_loss_has_a_ceiling():
    with np.errstate(all="raise", under="ignore"):
        for d in (50.0, 5000.0):
            assert np.isclose(nll(0, d, 0.0, 0.1), np.log(20))
            assert np.isclose(gradient(0, d, 0.0, 0.1), 0)
    # Moderately wrong pulls harder than extremely wrong.
    assert gradient(0, 2.0, 0.0, 0.1) > gradient(0, 6.0, 0.0, 0.1) > 0


def test_one_wrong_vote_among_many():
    # 20 votes: the first item wins 19 of them.
    # With noise, the best distance is larger, since the odd one is excused.
    d = np.linspace(0, 12, 1201)
    plain, noisy = (
        19 * nll(1, d, 0.0, noise) + nll(0, d, 0.0, noise) for noise in (0.0, 0.08)
    )
    assert np.isclose(d[plain.argmin()], np.log(19), atol=0.01)
    # 0.92 p + 0.04 = 0.95 gives p = 0.989.
    assert np.isclose(d[noisy.argmin()], np.log(0.91 / 0.01), atol=0.01)
