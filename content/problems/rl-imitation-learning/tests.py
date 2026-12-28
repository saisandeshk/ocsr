import random

from _load import load_solution

mod = load_solution(__file__)
clone, dagger = mod.clone, mod.dagger


def test_the_most_frequent_action_wins():
    assert clone([(0, 1), (0, 0), (0, 1), (2, -1)]) == {0: 1, 2: -1} and clone([]) == {}


def test_equally_frequent_ones_take_the_smallest():
    assert clone([(5, 1), (5, -1), (5, 0)]) == {5: -1} and clone(
        [(5, 1), (5, 0), (5, 0), (5, 1)]
    ) == {5: 0}


def test_the_first_drive_is_that_of_the_expert():
    calls = []
    policy = dagger(lambda p: -p, lambda who: calls.append(who) or [1, -1], 0)
    assert calls == ["expert"] and policy == {1: -1, -1: 1}


def test_later_drives_are_those_of_the_student():
    calls = []

    def record(who):
        calls.append(who if who == "expert" else dict(who))
        return [[0], [7], [8]][len(calls) - 1]

    policy = dagger(lambda p: p % 3, record, 2)
    assert calls == ["expert", {0: 0}, {0: 0, 7: 1}] and policy == {0: 0, 7: 1, 8: 2}


def test_all_examples_are_kept():
    # The expert is not always of the same opinion.
    answers = iter([1, 1, 1, 0, 0, 0, 0])
    drives = iter([[4, 4, 4], [4, 4], [4, 4]])
    seen = []
    policy = dagger(
        lambda p: next(answers),
        lambda who: seen.append(who if who == "expert" else dict(who)) or next(drives),
        2,
    )
    assert seen == ["expert", {4: 1}, {4: 1}] and policy == {4: 0}


def test_the_student_that_only_copies_crashes():
    random.seed(1)
    policy = dagger(mod.expert, mod.record, 0)
    assert set(policy) <= {-1, 0, 1} and mod.crashes(policy) > 200


def test_the_student_that_is_corrected_does_not():
    random.seed(2)
    policy = dagger(mod.expert, mod.record, 25)
    assert mod.crashes(policy) < 30 and all(policy[p] == mod.expert(p) for p in policy)
