import random

from _load import load_solution

shrink = load_solution(__file__).shrink


def counted(fails):
    """The same question, with a list of all inputs that it was asked about."""

    def ask(data):
        ask.runs.append(data)
        return fails(data)

    ask.runs = []
    return ask


def is_part(small, large):
    """Whether one can get the first from the second by leaving things out."""
    rest = iter(large)
    return all(x in rest for x in small)


def test_one_letter_is_found():
    assert shrink("aaaaaxaaaa", lambda s: "x" in s) == "x"
    assert shrink("x", lambda s: "x" in s) == "x"


def test_every_position_can_be_the_one():
    for n in (1, 2, 3, 7, 8, 13):
        for i in range(n):
            assert shrink(list(range(n)), lambda x: i in x) == [i]


def test_two_that_lie_far_apart_are_both_kept():
    assert shrink("(" + "." * 50 + ")", lambda s: "(" in s and ")" in s) == "()"
    data = list(range(200))
    assert shrink(data, lambda x: {3, 88, 197} <= set(x)) == [3, 88, 197]


def test_the_result_has_the_type_of_the_input():
    assert shrink(b"\x00\x01\xff\x01", lambda b: b"\xff" in b) == b"\xff"
    assert shrink([None, "x", None], lambda x: "x" in x) == ["x"]


def test_nothing_is_left_if_nothing_is_needed():
    assert shrink("abc", lambda s: True) == "" and shrink([1], lambda x: True) == []
    assert shrink("", lambda s: True) == ""


def test_all_is_left_if_all_is_needed():
    assert shrink("abcde", lambda s: s == "abcde") == "abcde"


def test_what_can_only_go_later_is_tried_again():
    # Each number needs the next larger one, except that 6 may go at any time.
    fails = lambda x: 0 in x and all(n + 1 not in x or n in x for n in range(6))
    assert shrink([0, 1, 2, 3, 4, 5, 6], fails) == [0]
    # "a" can go only after "b" is gone, and the piece "ab" is never tried.
    fails = lambda s: "x" in s and ("b" not in s or "a" in s)
    assert shrink("xab", fails) == "x"


def test_no_single_element_can_be_left_out():
    rng = random.Random(0)
    for _ in range(150):
        n = rng.randrange(1, 25)
        needed = [
            set(rng.sample(range(n), rng.randint(1, min(n, 4)))) for _ in range(3)
        ]
        fails = lambda x: any(need <= set(x) for need in needed)
        got = shrink(list(range(n)), fails)
        assert fails(got) and is_part(got, range(n))
        assert not any(fails(got[:i] + got[i + 1 :]) for i in range(len(got)))


def test_the_data_are_not_changed():
    data = list(range(20))
    shrink(data, lambda x: 7 in x)
    assert data == list(range(20))


def test_one_among_a_thousand_takes_few_runs():
    for culprit in (0, 1, 499, 500, 731, 999):
        ask = counted(lambda x: culprit in x)
        assert shrink(list(range(1000)), ask) == [culprit]
        assert len(ask.runs) <= 60


def test_only_parts_of_the_input_are_tried():
    ask = counted(lambda s: s.count("b") >= 2)
    assert shrink("abcabcabc", ask) == "bb"
    assert all(is_part(s, "abcabcabc") for s in ask.runs)
