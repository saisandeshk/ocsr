import hashlib
import json

from _load import load_solution

Pipeline = load_solution(__file__).Pipeline


def lab(log, **codes):
    """raw -> clean -> train -> report, and raw -> stats -> report.

    Each step writes its name into the log.
    """

    def step(name, needs, f):
        def run(*args):
            log.append(name)
            return f(*args)

        return codes.get(name, "v1"), needs, run

    return Pipeline(
        {
            "report": step("report", ["train", "stats"], lambda m, s: f"{m} of {s}"),
            "train": step("train", ["clean"], lambda d: sum(d)),
            "stats": step("stats", ["raw"], lambda d: len(d)),
            "clean": step("clean", ["raw"], lambda d: [x for x in d if x > 0]),
            "raw": step("raw", [], lambda: [3, -1, 4]),
        }
    )


def test_everything_runs_once_at_first():
    log, store = [], {}
    assert lab(log).result("report", store) == "7 of 3"
    assert (
        sorted(log) == ["clean", "raw", "report", "stats", "train"]
        and log[0] == "raw"
        and log[-1] == "report"
    )


def test_nothing_runs_if_nothing_has_changed():
    log, store = [], {}
    lab(log).result("report", store)
    log.clear()
    assert lab(log).result("report", store) == "7 of 3" and log == []


def test_a_change_reaches_only_what_comes_after_it():
    log, store = [], {}
    lab(log).result("report", store)
    log.clear()
    lab(log, clean="v2").result("report", store)
    assert log == ["clean", "train", "report"]
    log.clear()
    lab(log, clean="v2", stats="v2").result("report", store)
    assert log == ["stats", "report"]


def test_going_back_costs_nothing():
    log, store = [], {}
    for code in ("v1", "v2", "v1", "v2"):
        lab(log, raw=code).result("report", store)
    assert len(log) == 10


def test_steps_that_are_not_needed_do_not_run():
    log, store = [], {}
    assert lab(log).result("stats", store) == 3 and log == ["raw", "stats"]


def test_earlier_results_are_not_asked_for_if_the_step_is_known():
    log, store = [], {}
    p = lab(log)
    p.result("report", store)
    last = {p.key("report"): store[p.key("report")]}
    log.clear()
    assert lab(log).result("report", last) == "7 of 3" and log == []


def test_the_key_is_the_hash_that_was_asked_for():
    p = Pipeline({"a": ("one", [], lambda: 1), "b": ("two", ["a"], lambda x: x)})
    a = hashlib.sha256(json.dumps(["a", "one", []]).encode()).hexdigest()
    assert (
        p.key("a") == a
        and p.key("b")
        == hashlib.sha256(json.dumps(["b", "two", [a]]).encode()).hexdigest()
    )


def test_two_steps_of_one_version_are_not_confused():
    store = {}
    p = Pipeline({"a": ("v1", [], lambda: 1), "b": ("v1", [], lambda: 2)})
    assert (p.result("a", store), p.result("b", store)) == (1, 2)
