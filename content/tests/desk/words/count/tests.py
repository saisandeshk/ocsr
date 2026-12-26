import importlib.util
import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("count", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pairs(found):
    return [tuple(p) for p in found]


def test_words_come_in_their_order_and_in_small_letters(mine):
    assert list(mine.words("The cat saw THE dog")) == ["the", "cat", "saw", "the", "dog"]


def test_commas_quotation_marks_and_full_stops_belong_to_no_word(mine):
    assert list(mine.words('"Well!" thought Alice, "yes."')) == ["well", "thought", "alice", "yes"]


def test_a_dash_stands_between_two_words(mine):
    assert list(mine.words("the Cat--and it vanished")) == ["the", "cat", "and", "it", "vanished"]


def test_an_apostrophe_between_letters_belongs_to_the_word(mine):
    assert list(mine.words("Don't touch Alice's hat")) == ["don't", "touch", "alice's", "hat"]


def test_an_apostrophe_around_a_word_does_not(mine):
    assert list(mine.words("'Up' said the cats'")) == ["up", "said", "the", "cats"]


def test_a_line_break_ends_a_word_too(mine):
    assert list(mine.words("one\ntwo\n\nthree")) == ["one", "two", "three"]


def test_each_word_is_counted(mine):
    assert dict(mine.count(["the", "cat", "the", "dog", "the"])) == {"the": 3, "cat": 1, "dog": 1}


def test_no_words_no_counts(mine):
    assert dict(mine.count([])) == {}


def test_the_most_frequent_comes_first(mine):
    assert pairs(mine.most({"cat": 1, "the": 5, "dog": 3}, 2)) == [("the", 5), ("dog", 3)]


def test_equally_frequent_words_stand_in_the_order_of_the_alphabet(mine):
    assert pairs(mine.most({"tea": 2, "hat": 2, "cup": 2, "a": 1}, 3)) == [("cup", 2), ("hat", 2), ("tea", 2)]


def test_there_may_be_fewer_words_than_asked_for(mine):
    assert pairs(mine.most({"tea": 1}, 10)) == [("tea", 1)]


def test_the_program_prints_the_list(tmp_path):
    (tmp_path / "small.txt").write_text("A cat. The cat! And the CAT's cat--a hat.\n")
    r = subprocess.run([*PROGRAM, "small.txt"], cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert r.stderr == ""
    assert r.stdout.splitlines() == ["     3 cat", "     2 a", "     2 the", "     1 and", "     1 cat's", "     1 hat"]
