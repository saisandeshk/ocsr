import copy
import itertools
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
missing, plan = mod.missing, mod.plan

SHOP = {
    "browser": ["fox", "chrome"],
    "pay": ["card", "bill", "gift"],
    "login": [True, False],
}


def pair(a, x, b, y):
    return frozenset({(a, x), (b, y)})


def settings_of(*counts):
    """Settings a00, a01, ... with so many values each."""
    return {f"a{i:02}": list(range(n)) for i, n in enumerate(counts)}


def covers(settings, runs):
    """Whether each pair is there, asked one by one."""
    return all(
        any(run[a] == x and run[b] == y for run in runs)
        for a, b in itertools.combinations(settings, 2)
        for x in settings[a]
        for y in settings[b]
    )


def test_without_a_run_every_pair_is_missing():
    got = missing(SHOP, [])
    assert len(got) == 2 * 3 + 2 * 2 + 3 * 2
    assert pair("browser", "fox", "pay", "gift") in got
    assert pair("pay", "card", "login", False) in got


def test_a_run_covers_a_pair_for_each_two_settings():
    run = {"browser": "fox", "pay": "card", "login": True}
    gone = missing(SHOP, []) - missing(SHOP, [run])
    assert gone == {
        pair("browser", "fox", "pay", "card"),
        pair("browser", "fox", "login", True),
        pair("pay", "card", "login", True),
    }
    assert missing(SHOP, [run, run]) == missing(SHOP, [run])


def test_the_same_value_of_two_settings_is_not_confused():
    settings = {"in": ["png", "jpg"], "out": ["png", "jpg"]}
    runs = [{"in": "png", "out": "jpg"}]
    assert missing(settings, runs) == {
        pair("in", "png", "out", "png"),
        pair("in", "jpg", "out", "png"),
        pair("in", "jpg", "out", "jpg"),
    }


def test_the_order_of_the_settings_in_a_run_does_not_matter():
    runs = [
        {"login": a, "pay": b, "browser": c}
        for a in SHOP["login"]
        for b in SHOP["pay"]
        for c in SHOP["browser"]
    ]
    assert missing(SHOP, runs) == set()


def test_missing_agrees_with_asking_one_by_one():
    rng = random.Random(0)
    settings = settings_of(3, 2, 4, 2)
    everything = [
        dict(zip(settings, values)) for values in itertools.product(*settings.values())
    ]
    full = 0
    for n in range(8, 41):
        runs = rng.sample(everything, n)
        assert (missing(settings, runs) == set()) == covers(settings, runs)
        full += covers(settings, runs)
    assert 3 < full < 30


@pytest.mark.parametrize(
    "counts",
    [(2, 2), (3, 2, 2), (4, 3, 2, 2), (1, 3, 1, 2), (2, 2, 5), (3, 3, 3, 3)],
    ids=str,
)
def test_a_plan_has_every_pair_and_whole_runs(counts):
    settings = settings_of(*counts)
    runs = plan(settings)
    assert covers(settings, runs)
    for run in runs:
        assert run.keys() == settings.keys()
        assert all(value in settings[name] for name, value in run.items())


def test_two_settings_need_every_combination():
    runs = plan(settings_of(4, 3))
    assert len(runs) == 12 and covers(settings_of(4, 3), runs)


@pytest.mark.parametrize(
    "counts, most",
    [((2,) * 10, 16), ((5, 4, 3, 2, 2, 2), 30), ((2,) * 30, 30), ((3,) * 13, 35)],
    ids=["ten switches", "six mixed ones", "thirty switches", "thirteen with three"],
)
def test_many_settings_need_few_runs(counts, most):
    settings = settings_of(*counts)
    runs = plan(settings)
    assert covers(settings, runs) and len(runs) <= most


def test_the_settings_stay_as_they_are():
    settings, runs = copy.deepcopy(SHOP), plan(SHOP)
    before = copy.deepcopy(runs)
    missing(SHOP, runs)
    assert settings == SHOP and runs == before
