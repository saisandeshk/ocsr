import numpy as np
import pytest
from solution import accuracy, choice_scores

GIVEN = [np.array([-1.0, -2.0]), np.array([-4.0]), np.array([-3.0, -0.5, -0.1])]
ALONE = [np.array([-1.5, -2.5]), np.array([-9.0]), np.array([-3.5, -0.5, -0.1])]


def test_the_sum_adds_up_all_tokens():
    np.testing.assert_allclose(choice_scores(GIVEN, ALONE, "sum"), [-3.0, -4.0, -3.6])


def test_the_mean_divides_by_the_own_length():
    np.testing.assert_allclose(choice_scores(GIVEN, ALONE, "mean"), [-1.5, -4.0, -1.2])


def test_the_gain_is_what_the_question_has_added():
    np.testing.assert_allclose(choice_scores(GIVEN, ALONE, "gain"), [1.0, 5.0, 0.5])


def test_an_answer_can_lose_by_the_question():
    np.testing.assert_allclose(choice_scores([[-5.0]], [[-1.0]], "gain"), [-4.0])


def test_plain_lists_and_answers_of_one_length_work_too():
    given = [[-1, -2], [-3, -4]]
    np.testing.assert_allclose(choice_scores(given, given, "mean"), [-1.5, -3.5])


def test_another_way_is_an_error():
    with pytest.raises(ValueError):
        choice_scores(GIVEN, ALONE, "max")


def test_the_accuracy_depends_on_the_way():
    questions = [
        (GIVEN, ALONE, 0),
        (GIVEN, ALONE, 1),
        (GIVEN, ALONE, 1),
        (GIVEN, ALONE, 2),
    ]
    assert [accuracy(questions, how) for how in ("sum", "mean", "gain")] == [
        0.25,
        0.25,
        0.5,
    ]


def test_of_equal_answers_the_first_one_is_taken():
    twins = [[-1.0], [-1.0]]
    assert accuracy([(twins, twins, 0), (twins, twins, 1)], "sum") == 0.5
