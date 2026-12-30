import numpy as np

from _load import load_solution

_module = load_solution(__file__)
preference_probability, fit_ratings = (
    _module.preference_probability,
    _module.fit_ratings,
)


def _expected_wins(r, games):
    return games / (1 + np.exp(r - r[:, None]))


def _random_games(K, seed):
    games = np.random.default_rng(seed).integers(5, 50, size=(K, K))
    games = games + games.T
    np.fill_diagonal(games, 0)
    return games


def test_a_probability_by_hand():
    assert preference_probability(2.0, 2.0) == 0.5
    assert np.isclose(preference_probability(1 + np.log(3), 1.0), 0.75)
    assert np.isclose(preference_probability(1.0, 1 + np.log(3)), 0.25)
    assert isinstance(preference_probability(1.0, 0.0), float)


def test_very_large_differences():
    with np.errstate(over="raise", invalid="raise"):
        assert preference_probability(5000.0, 0.0) == 1
        assert preference_probability(0.0, 5000.0) == 0
        # Far below, the probability is e ** difference,
        # and 1 minus something would lose it.
        assert np.isclose(
            preference_probability(0.0, 50.0), np.exp(-50), rtol=1e-9, atol=0
        )


def test_two_players_by_hand():
    # 6 games of 8, so the odds are 3 and the difference is log 3.
    assert np.allclose(
        fit_ratings(np.array([[0, 6], [2, 0]])), [np.log(3) / 2, -np.log(3) / 2]
    )


def test_the_rounds_are_counted():
    # One round from strengths of 1: 3 / (4 / 2), 4 / (4 / 2 + 4 / 2) and 1 / (4 / 2).
    r = np.log([1.5, 1.0, 0.5])
    wins = np.array([[0, 3, 0], [1, 0, 3], [0, 1, 0]])
    assert np.allclose(fit_ratings(wins, rounds=1), r - r.mean())
    assert np.allclose(fit_ratings(wins, rounds=0), 0)


def test_a_chain_of_players_who_have_not_all_met():
    wins = np.array([[0, 3, 0], [1, 0, 3], [0, 1, 0]])
    assert np.allclose(fit_ratings(wins), [np.log(3), 0, -np.log(3)], atol=1e-6)


def test_the_true_ratings_come_back():
    # If everybody wins exactly as often as expected,
    # the ratings behind it are the best ones.
    r = np.array([1.2, 0.3, -0.1, -0.5, -0.9])
    wins = _expected_wins(r, _random_games(5, seed=0))
    assert np.allclose(fit_ratings(wins), r - r.mean(), atol=1e-6)


def test_everybody_has_won_as_often_as_expected():
    games = _random_games(6, seed=1)
    wins = np.triu(np.random.default_rng(2).binomial(games, 0.4), k=1)
    wins = wins + np.tril(games - wins.T, k=-1)
    r = fit_ratings(wins)
    assert r.shape == (6,) and abs(r.mean()) < 1e-9
    assert np.allclose(
        _expected_wins(r, games).sum(axis=1), wins.sum(axis=1), atol=1e-5
    )


def test_weak_opponents_do_not_make_a_player_strong():
    # Player 2 has won 42 of 61 games, more than anybody else.
    # But 40 of them were against the weak player 3.
    wins = np.array([[0, 5, 4, 0], [5, 0, 5, 0], [1, 1, 0, 40], [0, 0, 10, 0]])
    share = wins.sum(axis=1) / (wins + wins.T).sum(axis=1)
    r = fit_ratings(wins)
    assert share.argmax() == 2
    assert min(r[0], r[1]) > r[2] + 1 and r[2] > r[3] + 1


def test_the_table_stays_as_it_was():
    wins = np.array([[0, 6], [2, 0]])
    fit_ratings(wins, rounds=3)
    assert wins.tolist() == [[0, 6], [2, 0]]
