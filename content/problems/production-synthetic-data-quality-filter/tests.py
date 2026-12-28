import pytest
from solution import agreed, likeness, select


def test_the_answer_that_enough_attempts_gave():
    assert agreed([4, 7, 4, 4], 3) == 4
    assert agreed([4, 7, 4, 4], 4) is None


def test_attempts_without_an_answer_never_count():
    assert agreed([None, None, None, 5], 2) is None
    assert agreed([None, 5, 5, None, None], 2) == 5
    assert agreed([], 1) is None


def test_two_equally_frequent_answers_are_no_agreement():
    assert agreed(["a", "b", "b", "a", "c"], 2) is None


def test_zero_is_an_answer_like_any_other():
    assert agreed([0, 0, 1], 2) == 0


def test_likeness_counts_words_once_and_without_numbers():
    assert likeness("a b b c", "B c d") == pytest.approx(2 / 4)
    assert likeness("Tom has 5 apples.", "tom HAS 17 apples!") == 1.0
    assert likeness("one two", "three") == 0.0


def test_letters_of_other_languages_make_words_too():
    assert likeness("Wo ist das Café?", "das café, bitte") == pytest.approx(2 / 5)


def test_texts_without_words_are_alike():
    assert likeness("3 + 4 = ?", "") == 1.0


def test_a_question_that_is_too_much_like_an_earlier_one_goes():
    rows = [("a b c", [1, 1]), ("a b d", [2, 2]), ("x y z", [3, 3])]
    candidates = [{"question": q, "answers": a} for q, a in rows]
    assert [k["answer"] for k in select(candidates, 2, limit=0.5)] == [1, 3]
    assert [k["answer"] for k in select(candidates, 2, limit=0.51)] == [1, 2, 3]


def test_what_was_not_kept_does_not_stand_in_the_way():
    candidates = [
        {"question": "a b c", "answers": [1, 2]},
        {"question": "a b c", "answers": [5, 5]},
    ]
    assert select(candidates, 2, limit=0.3) == [{"question": "a b c", "answer": 5}]


def test_an_answer_of_zero_is_kept():
    assert select([{"question": "a", "answers": [0, 0]}], 2, 0.5) == [
        {"question": "a", "answer": 0}
    ]
