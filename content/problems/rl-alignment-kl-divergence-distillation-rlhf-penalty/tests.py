import numpy as np

from _load import load_solution

_module = load_solution(__file__)
distillation_loss, rlhf_kl_penalty = _module.distillation_loss, _module.rlhf_kl_penalty

HALF, QUARTER = np.array([[0.5, 0.5]]), np.array([[0.25, 0.75]])


def _random(N, V, seed):
    p = np.random.default_rng(seed).uniform(0.1, 1, size=(N, V))
    return p / p.sum(axis=1, keepdims=True)


def test_the_teacher_is_the_weight():
    # 1/2 log(2) + 1/2 log(2/3) = 1/2 log(4/3)
    assert np.isclose(distillation_loss(HALF, QUARTER), 0.5 * np.log(4 / 3))


def test_the_policy_is_the_weight():
    # 1/4 log(1/2) + 3/4 log(3/2)
    want = 0.25 * np.log(0.5) + 0.75 * np.log(1.5)
    assert np.isclose(rlhf_kl_penalty(QUARTER, HALF, 1.0), want)
    assert np.isclose(rlhf_kl_penalty(QUARTER, HALF, 0.1), 0.1 * want)


def test_equal_models_are_zero_apart():
    p = _random(4, 6, seed=0)
    assert abs(distillation_loss(p, p)) < 1e-12
    assert abs(rlhf_kl_penalty(p, p, 5.0)) < 1e-12


def test_a_sum_over_the_words_and_a_mean_over_the_rows():
    p, q = np.vstack([HALF, HALF, HALF]), np.vstack([QUARTER, HALF, HALF])
    assert np.isclose(distillation_loss(p, q), 0.5 * np.log(4 / 3) / 3)
    p, q = _random(5, 7, seed=1), _random(5, 7, seed=2)
    want = np.mean(
        [sum(a * np.log(a / b) for a, b in zip(*rows)) for rows in zip(p, q)]
    )
    assert np.isclose(distillation_loss(p, q), want)
    assert isinstance(distillation_loss(p, q), float) and isinstance(
        rlhf_kl_penalty(p, q, 1.0), float
    )


def test_a_word_without_weight_adds_nothing():
    p, q = np.array([[0.5, 0.5, 0.0, 0.0]]), np.array([[0.25, 0.25, 0.5, 0.0]])
    with np.errstate(all="raise"):
        assert np.isclose(distillation_loss(p, q), np.log(2))
        assert np.isclose(rlhf_kl_penalty(p, q, 2.0), 2 * np.log(2))


def test_what_the_other_finds_impossible_costs_infinitely_much():
    p, q = np.array([[0.5, 0.5], [1.0, 0.0]]), np.array([[1.0, 0.0], [1.0, 0.0]])
    with np.errstate(all="raise"):
        assert distillation_loss(p, q) == np.inf
        assert np.isclose(distillation_loss(q, p), np.log(2) / 2)


def test_nothing_is_added_to_the_probabilities():
    # A word with the probability 1e-20 costs 1/2 log(1/2 / 1e-20),
    # which a small number inside would cut off.
    got = distillation_loss(HALF, np.array([[1 - 1e-20, 1e-20]]))
    assert np.isclose(got, 0.5 * np.log(0.5) + 0.5 * np.log(0.5e20), rtol=1e-12)
