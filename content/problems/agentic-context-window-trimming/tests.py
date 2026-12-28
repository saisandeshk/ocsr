import copy

import pytest

from _load import load_solution

trim = load_solution(__file__).trim


def talk(*sizes):
    """ "s5 u3 a2 t9" as messages."""
    role = {"s": "system", "u": "user", "a": "assistant", "t": "tool"}
    return [
        {"role": role[x[0]], "text": x, "size": int(x[1:])}
        for x in " ".join(sizes).split()
    ]


def short(messages):
    return " ".join(
        ("-" if x["text"] == "[removed]" else "") + x["role"][0] + str(x["size"])
        for x in messages
    )


def test_a_short_talk_stays():
    t = talk("s5 u3 a2")
    assert trim(t, 10, 1) == t


def test_old_tool_answers_are_emptied_first():
    assert (
        short(trim(talk("s5 u3 a2 t50 a4 u3 a2 t60"), 82, 1))
        == "s5 u3 a2 -t3 a4 u3 a2 t60"
    )


def test_only_as_many_as_needed_are_emptied():
    assert short(trim(talk("s5 u1 t50 t50 t50"), 110, 0)) == "s5 u1 -t3 t50 t50"
    assert short(trim(talk("s5 u1 t50 t50 t50"), 109, 0)) == "s5 u1 -t3 t50 t50"
    assert short(trim(talk("s5 u1 t50 t50 t50"), 108, 0)) == "s5 u1 -t3 -t3 t50"


def test_the_last_answers_are_protected():
    assert short(trim(talk("s5 u3 t50 u3 t50 t50"), 115, 2)) == "s5 u3 -t3 u3 t50 t50"
    # Two may not be touched, so the whole first turn has to go.
    assert short(trim(talk("s5 u3 t50 u3 t50 t50"), 110, 2)) == "s5 u3 t50 t50"


def test_whole_turns_go_and_the_oldest_first():
    assert short(trim(talk("s5 u10 a10 u20 a20 u1 a1"), 50, 0)) == "s5 u20 a20 u1 a1"
    assert short(trim(talk("s5 u10 a10 u20 a20 u1 a1"), 40, 0)) == "s5 u1 a1"


def test_an_emptied_answer_stays_empty():
    assert (
        short(trim(talk("s5 u10 t50 a9 u20 t50 u1 t50"), 85, 1)) == "s5 u20 -t3 u1 t50"
    )


def test_tiny_answers_are_left_alone():
    assert short(trim(talk("s5 u1 t2 t3 t40 t9"), 30, 1)) == "s5 u1 t2 t3 -t3 t9"


def test_the_last_turn_always_stays():
    with pytest.raises(ValueError):
        trim(talk("s5 u10 a10 u20 a30"), 50, 0)
    assert short(trim(talk("s5 u10 a10 u20 a30"), 55, 0)) == "s5 u20 a30"


def test_nothing_that_is_passed_in_changes():
    t = talk("s5 u3 t50 u3 t60")
    before = copy.deepcopy(t)
    trim(t, 20, 0)
    assert t == before


def test_keeping_more_than_there_are():
    assert short(trim(talk("s5 u3 t50 u3 t10"), 25, 9)) == "s5 u3 t10"
