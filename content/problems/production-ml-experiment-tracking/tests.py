import copy

import pytest

from _load import load_solution

effect = load_solution(__file__).effect


def run(score, seed=1, **settings):
    return {"settings": settings, "seed": seed, "score": score}


def test_two_runs_that_differ_in_one_thing():
    assert effect([run(0.5, a=1, b=2), run(0.7, a=3, b=2)], "a") == [
        {1: (0.5, 0.5, 0.5), 3: (0.7, 0.7, 0.7)}
    ]


def test_runs_that_differ_in_two_things_say_nothing():
    runs = [run(0.5, a=1, b=2), run(0.7, a=3, b=4)]
    assert effect(runs, "a") == [] and effect(runs, "b") == []


def test_seeds_are_repeats():
    got = effect([run(1, 1, a=1), run(4, 2, a=1), run(2, 1, a=2), run(4, 3, a=1)], "a")
    assert (
        len(got) == 1
        and got[0][1] == pytest.approx((1, 3, 4))
        and got[0][2] == (2, 2, 2)
    )


def test_groups_and_values_keep_their_order():
    runs = [
        run(1, a=9, b="y"),
        run(2, a=1, b="x"),
        run(3, a=5, b="x"),
        run(4, a=1, b="y"),
        run(5, a=2, b="z"),
    ]
    got = effect(runs, "a")
    assert [list(g) for g in got] == [[9, 1], [1, 5]]


def test_a_missing_setting_counts_as_none():
    runs = [run(1, a=1), run(2, a=2, b=None), run(3, a=1, b=7)]
    assert effect(runs, "a") == [{1: (1, 1, 1), 2: (2, 2, 2)}]
    assert effect(runs, "b") == [{None: (1, 1, 1), 7: (3, 3, 3)}]


def test_the_order_inside_the_settings_does_not_matter():
    runs = [
        {"settings": {"a": 1, "b": 2}, "seed": 1, "score": 1},
        {"settings": {"b": 2, "a": 5}, "seed": 1, "score": 2},
    ]
    assert effect(runs, "a") == [{1: (1, 1, 1), 5: (2, 2, 2)}]


def test_other_settings_can_be_lists():
    runs = [
        run(1, layers=[64, 64], a=0),
        run(2, layers=[64, 64], a=1),
        run(3, layers=[64, 32], a=2),
    ]
    assert effect(runs, "a") == [{0: (1, 1, 1), 1: (2, 2, 2)}]


def test_a_setting_that_nobody_changed_has_no_effect():
    runs = [run(1, 1, a=1), run(2, 2, a=1)]
    assert (
        effect(runs, "a") == []
        and effect(runs, "unknown") == []
        and effect([], "a") == []
    )


def test_the_runs_stay_as_they_are():
    runs = [run(1, a=1, c=[1]), run(2, a=2, c=[1])]
    before = copy.deepcopy(runs)
    effect(runs, "a")
    assert runs == before
