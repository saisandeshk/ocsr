import numpy as np

from _load import load_solution

_module = load_solution(__file__)
pick_team = _module.pick_team


def _by_lists(predictions, y, rounds):
    team = []
    for _ in range(rounds):
        errors = [np.mean((np.mean([*team, p], axis=0) - y) ** 2) for p in predictions]
        team.append(predictions[errors.index(min(errors))])
    return [sum(p is member for member in team) / rounds for p in predictions]


def test_the_first_member_is_the_best_model():
    predictions = np.array([[3.0, 3], [1, 2], [0, 0]])
    assert pick_team(predictions, np.array([1.0, 1]), 1).tolist() == [0, 1, 0]


def test_errors_that_cancel():
    # Alone, model 0 is off by 1 and model 2 by 1.5.
    # Together they are off by 0.25, and 0 with 1 by 1.05.
    predictions = np.array([[6.0, 4.0], [6.1, 3.9], [3.5, 6.5]])
    assert pick_team(predictions, np.array([5.0, 5.0]), 2).tolist() == [0.5, 0, 0.5]


def test_a_model_can_be_chosen_again():
    # y = 1 lies at two thirds of the way from 3 to 0.
    predictions = np.array([[3.0], [0.0]])
    got = pick_team(predictions, np.array([1.0]), 3)
    assert np.allclose(got, [1 / 3, 2 / 3])


def test_random_models_against_plain_lists():
    for seed, rounds in enumerate((1, 2, 5, 6, 9, 12)):
        rng = np.random.default_rng(seed)
        y = rng.normal(size=20) + 3
        predictions = y + rng.normal(size=(8, 20)) * rng.uniform(0.5, 2, size=(8, 1))
        got = pick_team(predictions, y, rounds)
        assert got.shape == (8,) and np.allclose(
            got, _by_lists(list(predictions), y, rounds)
        )


def test_the_shares_add_up_to_one():
    rng = np.random.default_rng(1)
    got = pick_team(rng.normal(size=(5, 9)), rng.normal(size=9), 7)
    assert np.isclose(got.sum(), 1) and got.min() >= 0


def test_the_team_beats_its_best_member():
    rng = np.random.default_rng(2)
    y = rng.normal(size=500)
    predictions = y + rng.normal(size=(10, 500))
    team = pick_team(predictions, y, 30) @ predictions
    assert ((team - y) ** 2).mean() < 0.2 * ((predictions - y) ** 2).mean(axis=1).min()


def test_equal_models_go_by_their_number():
    predictions = np.array([[5.0, 5], [1, 1], [1, 1]])
    assert pick_team(predictions, np.zeros(2), 4).tolist() == [0, 1, 0]


def test_whole_numbers_and_unchanged_arguments():
    predictions, y = np.array([[1, 2, 3], [3, 2, 1]]), np.array([2, 2, 2])
    assert pick_team(predictions, y, 2).tolist() == [0.5, 0.5]
    assert predictions.tolist() == [[1, 2, 3], [3, 2, 1]] and y.tolist() == [2, 2, 2]
