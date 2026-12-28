import pytest
from solution import accuracy, final_number


def test_without_a_sign_the_last_number_counts():
    assert final_number("First 3, then 4. Together 7") == 7


def test_after_the_answer_is_the_first_number_counts():
    assert final_number("The answer is 12, since 5 + 7 = 12 and not 13") == 12
    assert final_number("the Answer Is 4. No: THE ANSWER IS 6, not 5.") == 6


def test_the_last_box_beats_everything_else():
    assert final_number(r"\boxed{3} or \boxed{ 8 }. The answer is 5 or 6") == 8


def test_a_point_that_ends_the_sentence_is_left_out():
    assert final_number("It is 20.") == 20
    assert final_number("It is 20.5.") == 20.5


def test_commas_join_groups_of_three_digits():
    assert final_number("So $1,250.50 in total.") == 1250.5
    assert final_number("There are 12,345,678 of them") == 12345678


def test_a_list_of_numbers_is_no_large_number():
    assert final_number("The answer is 1, 2 or 3") == 1
    assert final_number("x is 10,20") == 20
    assert final_number("The answer is 10,20") == 10


def test_a_minus_needs_free_space_before_it():
    assert final_number("x = -3") == -3
    assert final_number("The answer is -0.25.") == -0.25
    assert final_number("pages 10-12") == 12
    assert final_number("(a)-4") == 4


def test_signs_around_the_number_do_not_matter():
    assert final_number("The answer is **$18**") == 18
    assert final_number("about 45%") == 45


def test_a_place_without_a_number_ends_the_search():
    assert final_number(r"5 + 5 = 10, so \boxed{ten}") is None
    assert final_number("I count 3. The answer is unknown") is None
    assert final_number("no numbers at all") is None


def test_accuracy_counts_missing_numbers_as_wrong():
    texts = ["It is 4", "It is 5", "No idea", "The answer is 0.3333333."]
    assert accuracy(texts, [4, 6, 0, 1 / 3]) == pytest.approx(0.5)


def test_zero_is_an_answer_and_not_a_missing_one():
    assert final_number("The answer is 0") == 0.0
    assert accuracy(["The answer is 0"], [0]) == 1.0
