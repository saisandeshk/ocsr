import numpy as np
import pytest
from solution import answer_mask, labels


def places(ids, start, end):
    return np.flatnonzero(answer_mask(ids, start, end)).tolist()


def test_one_answer_goes_up_to_its_end_mark():
    assert places([1, 7, 30, 31, 9, 2], [7], 9) == [2, 3, 4]


def test_every_answer_of_a_conversation_is_found():
    assert places([7, 30, 9, 1, 40, 9, 7, 31, 32, 9], [7], 9) == [1, 2, 7, 8, 9]


def test_all_ids_of_the_start_mark_have_to_be_there():
    ids = [7, 8, 1, 7, 9, 9, 7, 8, 2, 30, 9]
    assert places(ids, [7, 8, 2], 9) == [9, 10]


def test_a_mark_that_begins_inside_of_its_own_false_start():
    # The mark is 7 7 8, and the ids have one 7 too many
    assert places([7, 7, 7, 8, 30, 9], [7, 7, 8], 9) == [4, 5]


def test_a_start_mark_within_an_answer_begins_nothing_new():
    ids = [7, 30, 7, 31, 9, 40]
    assert places(ids, [7], 9) == [1, 2, 3, 4]


def test_an_answer_that_was_cut_off_goes_to_the_end():
    assert places([1, 7, 30, 31], [7], 9) == [2, 3]


def test_an_empty_answer_is_fine():
    assert places([7, 9, 5], [7], 9) == [1]
    assert places([1, 2, 7], [7], 9) == []


def test_ids_without_the_mark_are_an_error():
    for ids in ([1, 2, 3], [7, 1], []):
        with pytest.raises(ValueError):
            answer_mask(ids, [7, 8], 9)


def test_labels_hold_the_tokens_of_the_answers():
    ids = np.array([4, 7, 30, 31, 9, 4])
    assert np.asarray(labels(ids, [7], 9)).tolist() == [-100, -100, 30, 31, 9, -100]
    assert np.asarray(labels(ids, [7], 9, ignore=-1)).tolist() == [
        -1,
        -1,
        30,
        31,
        9,
        -1,
    ]
    assert ids.tolist() == [4, 7, 30, 31, 9, 4]
