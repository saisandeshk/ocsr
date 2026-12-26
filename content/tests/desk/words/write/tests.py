import collections
import importlib.util
import json
import os
import random
import signal
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
TEXT = "the cat sat on the mat and the rat ran at the cat. that hat, the rat thought, sat on the cat. " * 3


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("write", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def in_time():
    """A loop that never ends is told after five seconds."""

    def late(*_):
        pytest.fail("It did not come to an end.", pytrace=False)

    signal.signal(signal.SIGALRM, late)
    signal.alarm(5)
    yield
    signal.alarm(0)


def plain(after):
    return {k: sorted(v) for k, v in after.items()}


def test_banana_with_two_letters_back(mine):
    assert plain(mine.learn("banana", 2)) == {"ba": ["n"], "an": ["a", "a"], "na": ["n"]}


def test_banana_with_one_letter_back(mine):
    assert plain(mine.learn("banana", 1)) == {"b": ["a"], "a": ["n", "n"], "n": ["a", "a"]}


def test_blanks_and_line_breaks_are_letters_too(mine):
    assert plain(mine.learn("a b\n", 1)) == {"a": [" "], " ": ["b"], "b": ["\n"]}


def test_a_text_that_is_too_short_teaches_nothing(mine):
    assert plain(mine.learn("ab", 2)) == {}


def test_it_begins_with_the_start_and_stops_at_the_length(mine):
    text = mine.write(mine.learn(TEXT, 3), "the", 120, random.Random(1))
    assert text.startswith("the")
    assert len(text) == 120, f"it should stop at 120 letters, and this text has {len(text)}"


def test_whatever_it_writes_came_next_in_the_text(mine):
    text = mine.write(mine.learn(TEXT, 3), "the", 400, random.Random(2))
    new = [text[i : i + 4] for i in range(len(text) - 3) if text[i : i + 4] not in TEXT]
    assert new == [], "these four letters never stand together in the text it learned from"


def test_what_came_often_is_written_often(mine):
    after = mine.learn("ab" * 30 + "ac" * 10 + "a", 1)
    dice = random.Random(3)
    drawn = collections.Counter(mine.write(after, "a", 2, dice)[1:] for _ in range(2000))
    assert set(drawn) == {"b", "c"}
    assert 0.70 < drawn["b"] / 2000 < 0.80, "after an a came b in three places of four"


def test_it_ends_where_nothing_ever_came_next(mine):
    assert mine.write(mine.learn("abcd", 1), "a", 100, random.Random(4)) == "abcd"


def test_the_program_writes_for_each_length(tmp_path):
    (tmp_path / "small.txt").write_text(TEXT * 4)
    r = subprocess.run([*PROGRAM, "small.txt"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert r.stderr == ""
    parts = r.stdout.split("=== It looks back ")[1:]
    assert [p[0] for p in parts] == ["1", "2", "4", "6"]
    assert all(len(p) > 300 for p in parts), "each time it writes 300 letters"
