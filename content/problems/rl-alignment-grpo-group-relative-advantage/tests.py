import itertools

import numpy as np
from solution import chance_to_learn, choose_questions


def test_two_answers_differ_in_two_of_four_cases():
    np.testing.assert_allclose(
        chance_to_learn(np.array([0.5, 0.25]), 2), [0.5, 2 * 0.25 * 0.75]
    )


def test_the_chance_agrees_with_all_possible_groups():
    p, G = 0.3, 5
    want = sum(
        np.prod([p if right else 1 - p for right in group])
        for group in itertools.product([True, False], repeat=G)
        if any(group) and not all(group)
    )
    np.testing.assert_allclose(chance_to_learn(np.array([p]), G), [want])


def test_what_is_certain_teaches_nothing():
    np.testing.assert_allclose(
        chance_to_learn(np.array([0.0, 1.0]), 8), [0, 0], atol=1e-12
    )


def test_a_single_answer_has_nothing_to_compare_with():
    np.testing.assert_allclose(
        chance_to_learn(np.array([0.0, 0.2, 0.5, 1.0]), 1), 0, atol=1e-12
    )


def test_the_result_has_the_shape_of_the_input():
    assert np.shape(chance_to_learn(np.full((3, 4), 0.4), 6)) == (3, 4)


def test_questions_in_the_middle_come_first():
    right, tried = np.array([20, 0, 9, 3]), np.array([20, 20, 20, 20])
    chosen = choose_questions(right, tried, 4, 4)
    assert np.asarray(chosen).tolist() == [2, 3, 0, 1]


def test_a_question_that_was_never_tried_counts_as_one_half():
    right, tried = np.array([5, 0, 4]), np.array([16, 0, 16])
    assert np.asarray(choose_questions(right, tried, 8, 1)).tolist() == [1]


def test_never_right_once_is_not_the_same_as_never_right_often():
    # 1/3 after one attempt and 1/102 after a hundred
    right, tried = np.array([0, 0]), np.array([100, 1])
    assert np.asarray(choose_questions(right, tried, 8, 2)).tolist() == [1, 0]


def test_equal_chances_go_to_the_smaller_number():
    # 2 of 10 and 8 of 10 are equally far from one half
    right, tried = np.array([8, 2, 2, 8, 5]), np.full(5, 10)
    assert np.asarray(choose_questions(right, tried, 7, 5)).tolist() == [4, 0, 1, 2, 3]


def test_the_counts_stay_as_they_were():
    right, tried = np.array([1, 2]), np.array([3, 4])
    choose_questions(right, tried, 8, 1)
    assert right.tolist() == [1, 2] and tried.tolist() == [3, 4]
