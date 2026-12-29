from collections import Counter

from _load import load_solution

mod = load_solution(__file__)
schedule, longest_wait = mod.schedule, mod.longest_wait

ALWAYS = range(10**9)


def test_two_equal_tasks_take_turns():
    tasks = {"a": (1, ALWAYS), "b": (1, ALWAYS)}
    assert schedule(tasks, 6) == ["a", "b", "a", "b", "a", "b"]


def test_a_double_weight_gets_two_of_three_ticks():
    tasks = {"a": (1, ALWAYS), "b": (2, ALWAYS)}
    assert schedule(tasks, 6) == ["a", "b", "b", "a", "b", "b"]


def test_nobody_runs_if_nobody_wants_to():
    tasks = {"a": (3, {1, 4})}
    assert schedule(tasks, 6) == [None, "a", None, None, "a", None]
    assert schedule({}, 2) == [None, None] and schedule(tasks, 0) == []


def test_shares_are_exact_to_one_tick():
    weights = {"a": 3, "b": 7, "c": 1, "d": 10}
    plan = schedule({n: (w, ALWAYS) for n, w in weights.items()}, 21 * 50)
    assert Counter(plan) == {n: 50 * w for n, w in weights.items()}
    # Never far from the share at any time, too.
    for end in range(1, 200):
        now = Counter(plan[:end])
        assert all(abs(now[n] - end * w / 21) < 2 for n, w in weights.items())


def test_many_thirds_make_a_whole():
    # In floating point, three times 1/3 and ten times 1/10 are not always 1.
    tasks = {"a": (10, ALWAYS), "b": (3, ALWAYS), "c": (1, ALWAYS)}
    plan = schedule(tasks, 14 * 30)
    assert plan == plan[:14] * 30


def test_a_sleeper_may_not_save_up_time():
    tasks = {"backup": (1, ALWAYS), "editor": (1, range(50, 200))}
    plan = schedule(tasks, 100)
    assert plan[:50] == ["backup"] * 50
    assert Counter(plan[50:]) == {"backup": 25, "editor": 25}
    assert longest_wait(plan, "backup", ALWAYS) == 1


def test_without_the_lift_the_sleeper_takes_it_all():
    tasks = {"backup": (1, ALWAYS), "editor": (1, range(50, 200))}
    plan = schedule(tasks, 100, lift=False)
    assert plan == ["backup"] * 50 + ["editor"] * 50
    assert longest_wait(plan, "backup", ALWAYS) == 50


def test_a_short_sleep_does_not_erase_what_was_used():
    # "a" has used more than its share. After one tick of sleep it still has.
    tasks = {"a": (1, {0, 1, 2, 3, 5, 6, 7, 8, 9, 10}), "b": (4, range(3, 20))}
    assert schedule(tasks, 11) == list("aaaabbbbabb")


def test_the_floor_never_goes_down():
    # Alone, "b" goes far ahead and leaves. "a" wakes up when nobody is there, and
    # still at the floor that "b" has left. Then "c" gets the same start as "a".
    late = range(12, 30)
    tasks = {
        "a": (1, {0, *range(9, 30)}),
        "b": (1, {*range(1, 8), *late}),
        "c": (1, late),
    }
    plan = schedule(tasks, 21)
    assert plan[:12] == ["a"] + ["b"] * 7 + [None] + ["a"] * 3
    assert Counter(plan[12:]) == {"a": 3, "b": 3, "c": 3}


def test_who_wakes_up_often_is_served_soon():
    keys = set(range(0, 400, 10))
    tasks = {"typing": (1, keys)} | {f"job {i}": (1, ALWAYS) for i in range(8)}
    plan = schedule(tasks, 400)
    assert sum(plan[t] == "typing" for t in keys) >= 39


def test_the_longest_wait_counts_only_ticks_that_were_wanted():
    plan = ["a", "b", "b", None, "b", "b", "b", "a"]
    assert longest_wait(plan, "a", range(8)) == 6
    assert longest_wait(plan, "a", {1, 2, 5, 6, 7}) == 2
    assert longest_wait(plan, "b", {1, 2, 4, 5}) == 0
    assert longest_wait([], "a", ALWAYS) == 0
