import math
import random

from _load import load_solution

mod = load_solution(__file__)
profile, gain = mod.profile, mod.gain


def by_ticks(events, end):
    """Looks at every moment: who is open, and who is the innermost one."""
    out = {name: [0, 0, 0] for name, *_ in events}
    for name, *_ in events:
        out[name][0] += 1
    for t in range(end):
        now = [e for e in events if e[1] <= t < e[2]]
        for name in {e[0] for e in now}:
            out[name][1] += 1
        if now:
            out[min(now, key=lambda e: e[2] - e[1])[0]][2] += 1
    return {name: tuple(x) for name, x in out.items()}


def tree(rng, start, end, out):
    """Calls inside of calls, with whole numbers as times."""
    out.append((rng.choice("abcd"), start, end))
    at = start
    while at < end:
        a = rng.randint(at, end)
        b = rng.randint(a, end)
        if b > a and (a, b) != (start, end) and b - a > 1:
            tree(rng, a, b, out)
        at = b + 1


def test_a_single_call_is_all_its_own():
    assert profile([("main", 3, 10)]) == {"main": (1, 7, 7)} and profile([]) == {}


def test_only_direct_calls_are_taken_away():
    events = [("a", 0, 10), ("b", 2, 8), ("c", 3, 5)]
    assert profile(events) == {"a": (1, 10, 4), "b": (1, 6, 4), "c": (1, 2, 2)}


def test_two_calls_one_after_the_other():
    # The second call of b begins when the first one ends.
    assert profile([("a", 0, 9), ("b", 1, 4), ("b", 4, 6)]) == {
        "a": (1, 9, 4),
        "b": (2, 5, 5),
    }


def test_a_function_that_calls_itself_counts_once_in_total():
    events = [("walk", 0, 10), ("walk", 1, 7), ("read", 2, 5), ("walk", 3, 4)]
    assert profile(events) == {"walk": (3, 10, 8), "read": (1, 3, 2)}


def test_the_order_of_the_events_makes_no_difference():
    rng = random.Random(3)
    events = [("a", 0, 20), ("b", 0, 12), ("c", 0, 5), ("b", 13, 20), ("c", 14, 15)]
    want = profile(events)
    assert want == {"a": (1, 20, 1), "b": (2, 19, 13), "c": (2, 6, 6)}
    for _ in range(10):
        rng.shuffle(events)
        assert profile(events) == want


def test_random_calls_agree_with_a_look_at_every_moment():
    rng = random.Random(0)
    for _ in range(60):
        events = []
        tree(rng, 0, 60, events)
        if len({e[1:] for e in events}) == len(events):
            assert profile(events) == by_ticks(events, 60)


def test_what_a_faster_function_brings():
    seen = {"a": (1, 100, 20), "b": (4, 80, 80)}
    assert math.isclose(gain(seen, "b", 4), 100 / 40) and math.isclose(
        gain(seen, "a", 1e12), 1.25
    )
    assert gain(seen, "a", 1) == 1


def test_gaps_between_the_calls_do_not_count():
    seen = profile([("a", 0, 10), ("b", 90, 100)])
    assert math.isclose(gain(seen, "a", 4), 20 / 12.5)
