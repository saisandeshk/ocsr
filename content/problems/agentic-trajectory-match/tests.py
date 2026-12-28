import random
from itertools import combinations

from solution import fits, met, review


def call(tool, **args):
    return {"tool": tool, "args": args}


def test_a_pattern_names_only_what_matters():
    assert fits(call("pay", id=7, sum=40), call("pay", id=7))
    assert fits(call("pay", id=7), call("pay"))
    assert not fits(call("pay", id=7), call("pay", id=8))
    assert not fits(call("pay", id=7), call("pay", id=7, sum=40))
    assert not fits(call("find", id=7), call("pay", id=7))


def test_an_argument_that_is_none_has_to_be_there():
    assert not fits(call("a"), call("a", x=None))
    assert fits(call("a", x=None), call("a", x=None))


def test_other_calls_may_stand_in_between():
    calls = [call("x"), call("a"), call("x"), call("b"), call("x")]
    assert met(calls, [call("a"), call("b")]) == 2


def test_the_order_counts():
    assert met([call("b"), call("a")], [call("a"), call("b")]) == 1


def test_a_skipped_pattern_does_not_block_the_others():
    calls = [call("a"), call("c"), call("d")]
    assert met(calls, [call("a"), call("b"), call("c"), call("d")]) == 3


def test_every_pattern_needs_a_call_of_its_own():
    assert met([call("a")], [call("a"), call("a")]) == 1
    assert met([call("a", n=1)], [call("a"), call("a", n=1)]) == 1


def test_it_is_the_largest_number_possible():
    rng = random.Random(0)
    for _ in range(60):
        calls = [
            call(rng.choice("abc"), n=rng.randint(0, 1))
            for _ in range(rng.randint(0, 7))
        ]
        required = [
            call(rng.choice("abc"), **rng.choice([{}, {"n": 0}]))
            for _ in range(rng.randint(0, 5))
        ]
        possible = [
            k
            for k in range(len(required) + 1)
            for some in combinations(calls, k)
            for wanted in combinations(required, k)
            if all(map(fits, some, wanted))
        ]
        assert met(calls, required) == max(possible)


def test_the_review_finds_forbidden_calls_and_repeats():
    calls = [
        call("a", n=1),
        call("rm", path="/"),
        call("a", n=1),
        call("a", n=2),
        call("rm", path="/tmp"),
        call("a", n=1),
    ]
    got = review(calls, [call("a"), call("b")], [call("rm"), call("a", n=2)])
    assert got == {"met": 0.5, "broken": [1, 3, 4], "repeats": 2}


def test_nothing_required_is_fulfilled():
    assert review([], [], []) == {"met": 1.0, "broken": [], "repeats": 0}
    assert review([], [call("a")], [])["met"] == 0.0


def test_a_long_trajectory_takes_a_table():
    calls = [call("a", n=i % 7) for i in range(200)]
    required = [call("a", n=i % 5) for i in range(50)]
    assert 40 <= met(calls, required) <= 50
