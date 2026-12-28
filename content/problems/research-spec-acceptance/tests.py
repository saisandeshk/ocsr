import numpy as np

from _load import load_solution

acceptance_prob = load_solution(__file__).acceptance_prob


def test_what_the_large_model_likes_more_always_stays():
    assert acceptance_prob(0.6, 0.3) == 1.0
    assert acceptance_prob(0.31, 0.3) == 1.0


def test_what_it_likes_less_stays_in_proportion():
    assert np.isclose(acceptance_prob(0.2, 0.4), 0.5)
    assert np.isclose(acceptance_prob(0.09, 0.9), 0.1)


def test_equal_probabilities_always_stay():
    assert acceptance_prob(0.3, 0.3) == 1.0


def test_what_the_large_model_rules_out_never_stays():
    assert acceptance_prob(0.0, 0.5) == 0.0


def test_two_numbers_give_a_float():
    assert type(acceptance_prob(0.2, 0.4)) is float
    assert type(acceptance_prob(1, 1)) is float


def test_a_whole_draft_at_once():
    got = acceptance_prob(
        np.array([0.6, 0.2, 0.09, 0.0]), np.array([0.3, 0.4, 0.9, 0.1])
    )
    assert isinstance(got, np.ndarray) and got.shape == (4,)
    assert np.allclose(got, [1.0, 0.5, 0.1, 0.0])


def test_no_token_is_written_too_often():
    # Drawn with q and kept: this must be the smaller one of p and q for each token.
    rng = np.random.default_rng(0)
    p, q = rng.dirichlet(np.ones(50)), rng.dirichlet(np.ones(50))
    assert np.allclose(q * acceptance_prob(p, q), np.minimum(p, q))
