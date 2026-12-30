import numpy as np
import pytest
from solution import assign, dropped


def random_scores(N, E, seed):
    rng = np.random.default_rng(seed)
    return rng.permutation(N * E).reshape(N, E).astype(float)


def test_with_enough_seats_everybody_gets_the_first_choice():
    scores = random_scores(20, 4, 0)
    np.testing.assert_array_equal(assign(scores, 20), scores.argmax(axis=1))
    assert dropped(scores, 20) == 0.0


def test_the_word_that_fits_least_has_to_move_on():
    scores = np.array([[9.0, 1.0], [8.0, 2.0], [7.0, 3.0]])
    assert np.asarray(assign(scores, 2)).tolist() == [0, 0, 1]


def test_a_seat_can_be_lost_again():
    # Word 0 sits with expert 1, until word 1 is turned down by expert 0 and comes along
    scores = np.array([[0.0, 4.0], [5.0, 4.5], [6.0, 1.0]])
    assert np.asarray(assign(scores, 1)).tolist() == [-1, 1, 0]


def test_without_enough_seats_somebody_goes_without():
    result = np.asarray(assign(random_scores(10, 3, 1), 2))
    assert (result == -1).sum() == 4
    assert np.bincount(result[result >= 0], minlength=3).tolist() == [2, 2, 2]


def test_no_expert_has_more_words_than_seats():
    for seed in range(10):
        result = np.asarray(assign(random_scores(30, 5, seed), 7))
        assert (result >= 0).all()
        assert np.bincount(result, minlength=5).max() <= 7


def test_nobody_would_rather_have_each_other():
    for seed in range(20):
        N, E, seats = 24, 5, 4
        scores = random_scores(N, E, seed)
        result = np.asarray(assign(scores, seats))
        for word in range(N):
            for expert in range(E):
                mine = scores[word, result[word]] if result[word] >= 0 else -1
                there = scores[result == expert, expert]
                wants = scores[word, expert] > mine
                welcome = len(there) < seats or scores[word, expert] > there.min()
                assert not (wants and welcome and result[word] != expert)


def test_with_one_try_the_rest_is_dropped():
    # Expert 1 is the first choice of three words
    scores = np.array([[1.0, 2.0], [3.0, 5.0], [6.0, 4.0], [0.0, 9.0]])
    assert dropped(scores, 1) == pytest.approx(2 / 4)
    assert dropped(scores, 2) == pytest.approx(1 / 4)
    assert type(dropped(scores, 1)) is float


def test_the_first_choice_is_the_highest_score():
    # All three want expert 2.
    scores = np.array([[1.0, 2.0, 9.0], [2.0, 1.0, 8.0], [3.0, 4.0, 7.0]])
    assert dropped(scores, 1) == pytest.approx(2 / 3)


def test_the_scores_stay_as_they_were():
    scores = random_scores(6, 2, 3)
    before = scores.copy()
    assign(scores, 1)
    np.testing.assert_array_equal(scores, before)
