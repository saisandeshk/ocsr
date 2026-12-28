import copy
import itertools
import math

from _load import load_solution

mod = load_solution(__file__)
rebuild, best_order = mod.rebuild, mod.best_order


def step(name, files="", seconds=1, needs=""):
    return {
        "name": name,
        "files": files.split(),
        "seconds": seconds,
        "needs": needs.split(),
    }


def names(steps):
    return [s["name"] for s in steps]


def cost(order, chance):
    """The expected time by going through all combinations of changed files."""
    files = sorted(chance)
    total = 0.0
    for changed in itertools.product([False, True], repeat=len(files)):
        p = math.prod(chance[f] if c else 1 - chance[f] for f, c in zip(files, changed))
        again = names(order)[len(order) :]
        for i, s in enumerate(order):
            if any(c and f in s["files"] for f, c in zip(files, changed)):
                again = names(order)[i:]
                break
        total += p * sum(s["seconds"] for s in order if s["name"] in again)
    return total


def cheapest(steps, chance):
    good = []
    for order in itertools.permutations(steps):
        place = {s["name"]: i for i, s in enumerate(order)}
        if all(place[n] < place[s["name"]] for s in order for n in s["needs"]):
            good.append(cost(order, chance))
    return min(good)


STEPS = [
    step("base", seconds=20),
    step("all", "app wants", needs="base"),
    step("list", "wants", needs="base"),
    step("install", seconds=90, needs="list"),
]


def test_all_steps_after_the_changed_one_run_again():
    assert rebuild(STEPS, {"app"}) == ["all", "list", "install"] and rebuild(
        STEPS, {"wants", "app"}
    ) == ["all", "list", "install"]


def test_a_later_change_leaves_the_steps_before_it():
    order = [step("a", "x"), step("b"), step("c", "y z"), step("d")]
    assert rebuild(order, {"z"}) == ["c", "d"] and rebuild(order, {"z", "x"}) == [
        "a",
        "b",
        "c",
        "d",
    ]


def test_nothing_changed_or_nothing_that_is_copied():
    assert (
        rebuild(STEPS, set()) == []
        and rebuild(STEPS, {"notes.txt"}) == []
        and rebuild([], {"app"}) == []
    )


def test_the_slow_step_goes_above_the_file_that_changes():
    best = best_order(STEPS, {"app": 0.9, "wants": 0.05})
    assert names(best) == ["base", "list", "install", "all"]


def test_every_step_comes_after_what_it_needs():
    # The compiler is slow and depends on a file that changes often.
    # It must stay behind it all the same.
    steps = [
        step("run", "", 5, "build"),
        step("build", "", 60, "source"),
        step("source", "main.c", 1),
    ]
    assert names(best_order(steps, {"main.c": 0.95})) == ["source", "build", "run"]


def test_the_expected_time_is_the_lowest_of_all_orders():
    steps = [
        step("tools", "", 30),
        step("data", "data.csv", 40),
        step("wants", "wants", 1),
        step("install", "", 50, "wants tools"),
        step("code", "app wants", 1, "tools"),
        step("tests", "", 12, "code install"),
    ]
    for chance in (
        {"data.csv": 0.3, "wants": 0.2, "app": 0.8},
        {"data.csv": 0.02, "wants": 0.5, "app": 0.5},
    ):
        got = best_order(steps, chance)
        assert sorted(names(got)) == sorted(names(steps))
        assert math.isclose(cost(got, chance), cheapest(steps, chance), rel_tol=1e-9)


def test_a_file_that_is_copied_twice_counts_once():
    # b copies the same file as a. Counted twice, it would look worse than c.
    steps = [
        step("a", "x", 1),
        step("b", "x", 10, "a"),
        step("c", "y", 10, "a"),
        step("d", "", 100, "b"),
    ]
    chance = {"x": 0.5, "y": 0.3}
    got = best_order(steps, chance)
    assert names(got) == ["a", "b", "d", "c"]


def test_the_steps_themselves_come_back_unchanged():
    before = copy.deepcopy(STEPS)
    got = best_order(STEPS, {"app": 0.5, "wants": 0.5})
    assert (
        STEPS == before
        and all(any(s is t for t in STEPS) for s in got)
        and len(got) == 4
    )
