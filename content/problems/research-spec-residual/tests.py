import numpy as np

from _load import load_solution

residual_distribution = load_solution(__file__).residual_distribution


def test_the_table_of_the_page():
    p, q = np.array([0.10, 0.50, 0.25, 0.15]), np.array([0.40, 0.30, 0.20, 0.10])
    assert np.allclose(residual_distribution(p, q), [0, 2 / 3, 1 / 6, 1 / 6])


def test_only_one_token_is_missing():
    assert np.allclose(
        residual_distribution(np.array([0.6, 0.4]), np.array([0.3, 0.7])), [1.0, 0.0]
    )
    assert np.allclose(
        residual_distribution(np.array([0.2, 0.8]), np.array([0.5, 0.5])), [0.0, 1.0]
    )


def test_what_the_small_model_likes_more_never_comes():
    rng = np.random.default_rng(2)
    p, q = rng.dirichlet(np.ones(30)), rng.dirichlet(np.ones(30))
    r = residual_distribution(p, q)
    assert (r[q >= p] == 0).all() and (r[p > q] > 0).all()
    assert np.isclose(r.sum(), 1.0)


def test_with_nothing_in_common_it_is_the_large_model():
    p, q = np.array([0.0, 0.25, 0.75]), np.array([1.0, 0.0, 0.0])
    assert np.allclose(residual_distribution(p, q), p)


def test_two_equal_models_give_no_nan():
    p = np.array([0.2, 0.3, 0.5])
    with np.errstate(all="raise"):
        assert np.allclose(residual_distribution(p, p.copy()), p)


def test_both_ways_together_give_the_large_model():
    rng = np.random.default_rng(5)
    for _ in range(20):
        p, q = rng.dirichlet(np.ones(8)), rng.dirichlet(np.ones(8))
        kept = np.minimum(p, q)
        assert np.allclose(kept + (1 - kept.sum()) * residual_distribution(p, q), p)


def test_a_simulation_ends_at_the_large_model():
    rng = np.random.default_rng(0)
    p, q = np.array([0.1, 0.6, 0.3]), np.array([0.5, 0.3, 0.2])
    drawn = rng.choice(3, size=40000, p=q)
    kept = rng.random(40000) < np.minimum(1, p / q)[drawn]
    text = np.where(
        kept, drawn, rng.choice(3, size=40000, p=residual_distribution(p, q))
    )
    assert np.allclose(np.bincount(text, minlength=3) / 40000, p, atol=0.012)


def test_the_probabilities_are_left_as_they_were():
    p, q = np.array([0.6, 0.4]), np.array([0.3, 0.7])
    residual_distribution(p, q)[0] = 5
    residual_distribution(p, p)[0] = 5
    assert np.array_equal(p, [0.6, 0.4]) and np.array_equal(q, [0.3, 0.7])
