import numpy as np

from _load import load_solution

sigmoid = load_solution(__file__).sigmoid


def quietly(z):
    """An overflow is an error here, not a warning."""
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        return sigmoid(z)


def test_a_score_of_0_is_one_half():
    assert np.allclose(sigmoid(np.array([0.0])), 0.5)


def test_odds_of_4_to_1():
    assert np.allclose(sigmoid(np.log([4.0, 0.25, 1.0])), [0.8, 0.2, 0.5])


def test_both_sides_add_up_to_1():
    z = np.linspace(-20, 20, 81)
    assert np.allclose(sigmoid(z) + sigmoid(-z), 1)


def test_it_only_ever_grows():
    assert (np.diff(sigmoid(np.linspace(-30, 30, 200))) > 0).all()


def test_large_scores_do_not_overflow():
    assert np.array_equal(
        quietly(np.array([-1e5, 1e5, -np.inf, np.inf])), [0.0, 1.0, 0.0, 1.0]
    )


def test_tiny_probabilities_keep_their_digits():
    # Far below 0, the sigmoid is e^z.
    z = np.array([-40.0, -300.0, -600.0, -700.0])
    assert np.allclose(quietly(z) / np.exp(z), 1.0)


def test_any_shape_goes_through():
    z = np.random.default_rng(0).normal(size=(3, 1, 4))
    assert sigmoid(z).shape == (3, 1, 4)
    assert np.allclose(sigmoid(z)[2, 0, 1], 1 / (1 + np.exp(-z[2, 0, 1])))


def test_whole_numbers_are_taken_too():
    assert np.allclose(sigmoid(np.array([0, 1, -1000])), [0.5, 0.7310585786, 0.0])


def test_the_scores_are_left_as_they_were():
    z = np.array([-3.0, 2.0])
    sigmoid(z)
    assert np.array_equal(z, [-3.0, 2.0])
