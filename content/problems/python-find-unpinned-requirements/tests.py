import copy
import itertools
import random

import pytest

from _load import load_solution

resolve = load_solution(__file__).resolve
ANY = ((0,), (99,))


def fits(answer, wants, releases):
    """Every wish is met: the ones at the beginning,
    and those of each version that was chosen."""
    wishes = list(wants.items()) + [
        w for p, v in answer.items() for w in releases[p][v].items()
    ]
    return all(p in answer and low <= answer[p] < high for p, (low, high) in wishes)


def test_the_newest_one_is_taken():
    assert resolve({"a": ANY}, {"a": {(1, 9): {}, (1, 10): {}, (0, 5): {}}}) == {
        "a": (1, 10)
    }


def test_the_upper_end_of_a_range_is_outside():
    a = {"a": {(1,): {}, (2,): {}, (3,): {}}}
    assert resolve({"a": ((1,), (3,))}, a) == {"a": (2,)}
    assert resolve({"a": ((3,), (4,))}, a) == {"a": (3,)}


def test_what_a_package_needs_comes_along():
    releases = {
        "a": {(1,): {"b": ANY}},
        "b": {(4,): {"c": ((1,), (2,))}},
        "c": {(1,): {}, (2,): {}},
        "d": {(1,): {}},
    }
    assert resolve({"a": ANY}, releases) == {"a": (1,), "b": (4,), "c": (1,)}


def test_a_choice_that_leads_nowhere_is_taken_back():
    releases = {
        "a": {(2,): {"c": ((2,), (3,))}, (1,): {"c": ((1,), (3,))}},
        "b": {(1,): {"c": ((1,), (2,))}},
        "c": {(1,): {}, (2,): {}},
    }
    assert resolve({"a": ANY, "b": ANY}, releases) == {"a": (1,), "b": (1,), "c": (1,)}


def test_nothing_is_left_over_from_a_dead_end():
    # The newest "a" would need "x", but then nothing fits.
    # "x" must not be in the answer.
    releases = {
        "a": {(2,): {"x": ANY, "b": ((9,), (10,))}, (1,): {}},
        "x": {(1,): {}},
        "b": {(1,): {}},
    }
    assert resolve({"a": ANY, "b": ANY}, releases) == {"a": (1,), "b": (1,)}


def test_two_packages_may_need_each_other():
    releases = {"a": {(1,): {"b": ANY}}, "b": {(1,): {"a": ANY}}}
    assert resolve({"a": ANY}, releases) == {"a": (1,), "b": (1,)}


def test_wishes_that_contradict_each_other_are_refused():
    releases = {
        "a": {(1,): {"c": ((2,), (3,))}},
        "b": {(1,): {"c": ((1,), (2,))}},
        "c": {(1,): {}, (2,): {}},
    }
    with pytest.raises(ValueError):
        resolve({"a": ANY, "b": ANY}, releases)
    with pytest.raises(ValueError):
        resolve({"nobody-knows-it": ANY}, releases)


def test_a_solution_is_found_whenever_there_is_one():
    rng = random.Random(0)
    names, found = "abcd", 0
    for _ in range(300):
        span = lambda: ((low := rng.randint(1, 3),), (low + rng.randint(1, 2),))
        releases = {
            p: {
                (v,): {q: span() for q in names if q != p and rng.random() < 0.4}
                for v in (1, 2, 3)
            }
            for p in names
        }
        wants = {p: span() for p in rng.sample(names, 2)}
        choices = [[None, (1,), (2,), (3,)]] * 4
        possible = any(
            fits({p: v for p, v in zip(names, c) if v}, wants, releases)
            for c in itertools.product(*choices)
        )
        try:
            answer = resolve(wants, releases)
        except ValueError:
            assert not possible
        else:
            assert fits(answer, wants, releases)
            found += 1
    assert 50 < found < 300


def test_the_arguments_are_not_changed():
    wants, releases = {"a": ANY}, {"a": {(1,): {"b": ANY}}, "b": {(1,): {}}}
    before = copy.deepcopy((wants, releases))
    resolve(wants, releases)
    assert (wants, releases) == before
