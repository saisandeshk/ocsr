import random
import tracemalloc

import pytest

from _load import load_solution

mod = load_solution(__file__)
Editor = mod.Editor


def write(editor, text, at=None):
    at = len(editor.text) if at is None else at
    for i, letter in enumerate(text):
        editor.replace(at + i, at + i, letter)


def test_forward_and_backward():
    e = Editor("abc")
    assert e.undo() is False and e.redo() is False
    e.replace(1, 2, "XYZ")
    e.replace(0, 1, "")
    assert e.text == "XYZc"
    assert e.undo() is True and e.text == "aXYZc"
    assert e.undo() is True and e.text == "abc" and e.undo() is False
    assert e.redo() is True and e.redo() is True and e.text == "XYZc"
    assert e.redo() is False


def test_places_outside_of_the_text():
    e = Editor("abc")
    for start, end in ((-1, 0), (2, 1), (0, 4), (4, 4)):
        with pytest.raises(ValueError):
            e.replace(start, end, "x")
    assert e.text == "abc" and e.undo() is False


def test_a_word_is_one_step():
    e = Editor()
    write(e, "to be  or")
    texts = [e.text]
    while e.undo():
        texts.append(e.text)
    assert texts == ["to be  or", "to be  ", "to be ", "to ", ""]


def test_only_what_follows_directly_belongs_together():
    e = Editor()
    write(e, "ab")
    write(e, "cd", at=0)
    e.replace(4, 4, "e")
    e.replace(4, 5, "f")
    e.replace(5, 5, "g")
    texts = [e.text]
    while e.undo():
        texts.append(e.text)
    assert texts == ["cdabfg", "cdabf", "cdabe", "cdab", "ab", ""]


def test_a_step_is_closed_by_undo_and_redo():
    e = Editor()
    write(e, "ab")
    e.replace(0, 0, "x")
    e.undo()
    write(e, "cd")
    assert e.text == "abcd" and e.undo() and e.text == "ab"
    e.redo()
    write(e, "e")
    e.undo()
    assert e.text == "abcd"


def test_a_new_change_ends_the_redoing():
    e = Editor("x")
    e.replace(0, 1, "y")
    e.undo()
    e.replace(1, 1, "z")
    assert e.redo() is False and e.text == "xz"


def test_nothing_new_is_no_step():
    e = Editor("abc")
    e.replace(0, 1, "z")
    e.undo()
    e.replace(1, 2, "b")
    e.replace(2, 2, "")
    with e.together():
        pass
    assert e.redo() is True and e.text == "zbc"


def test_a_block_is_one_step():
    e = Editor("one two")
    write(e, "!")
    with e.together():
        e.replace(0, 3, "1")
        with e.together():
            e.replace(2, 5, "2")
        write(e, "?")
    write(e, ".")
    assert e.text == "1 2!?."
    e.undo()
    assert e.text == "1 2!?"
    e.undo()
    assert e.text == "one two!"
    e.redo()
    assert e.text == "1 2!?"


def test_a_block_does_not_grow_afterward():
    e = Editor()
    write(e, "ab")
    with e.together():
        write(e, "c")
    write(e, "d")
    texts = [e.text]
    while e.undo():
        texts.append(e.text)
    assert texts == ["abcd", "abc", "ab", ""]


def test_a_failed_block_leaves_no_trace():
    e = Editor("abc")
    e.replace(0, 1, "x")
    e.undo()
    with pytest.raises(ValueError):
        with e.together():
            e.replace(0, 0, "12")
            e.replace(4, 5, "")
            e.replace(99, 99, "?")
    assert e.text == "abc"
    assert e.redo() is True and e.text == "xbc"
    e.replace(3, 3, "d")
    assert e.undo() and e.text == "xbc"


def test_random_changes_against_copies_of_the_text():
    rng = random.Random(1)
    for _ in range(40):
        e = Editor("start")
        texts, place = ["start"], 0
        for _ in range(60):
            action = rng.random()
            if action < 0.3:
                assert e.undo() == (place > 0)
                place = max(place - 1, 0)
            elif action < 0.5:
                assert e.redo() == (place < len(texts) - 1)
                place = min(place + 1, len(texts) - 1)
            else:
                with e.together():
                    for _ in range(rng.randint(1, 3)):
                        a, b = sorted(rng.randint(0, len(e.text)) for _ in range(2))
                        e.replace(a, b, rng.choice(["", "x", "yz"]))
                if e.text != texts[place]:
                    place += 1
                    texts[place:] = [e.text]
                else:
                    # Several changes can cancel each other. Then start over.
                    e, texts, place = Editor(e.text), [e.text], 0
            assert e.text == texts[place]


def test_a_large_text_is_not_copied_for_each_step():
    e = Editor("a" * 1_000_000)
    tracemalloc.start()
    for i in range(400):
        e.replace(i * 2000, i * 2000 + 1, "b")
    used = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    assert used < 10_000_000
    while e.undo():
        pass
    assert e.text == "a" * 1_000_000
