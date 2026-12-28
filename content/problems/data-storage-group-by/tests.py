import random

from _load import load_solution

mod = load_solution(__file__)
partial, merge, finish = mod.partial, mod.merge, mod.finish


def test_a_summary_has_the_count_and_the_sum():
    assert partial([("a", 3), ("b", 5), ("a", 4)]) == {"a": (2, 7), "b": (1, 5)}


def test_unknown_values_do_not_count():
    assert partial([("a", 3), ("a", None), ("b", None)]) == {"a": (1, 3), "b": (0, 0)}


def test_a_zero_is_a_known_value():
    assert partial([("a", 0), ("a", 4)]) == {"a": (2, 4)}


def test_the_rows_are_read_only_once():
    assert partial((k, 1) for k in "aab") == {"a": (2, 2), "b": (1, 1)}


def test_merging_adds_what_both_have():
    assert merge({"a": (2, 24), "b": (1, 20)}, {"a": (1, 30), "c": (0, 0)}) == {
        "a": (3, 54),
        "b": (1, 20),
        "c": (0, 0),
    }


def test_an_empty_summary_changes_nothing():
    summary = {"a": (2, 24)}
    assert merge({}, summary) == merge(summary, {}) == summary and merge({}, {}) == {}


def test_the_mean_at_the_end():
    assert finish({"a": (4, 10), "b": (0, 0)}) == {"a": 2.5, "b": None}


def test_merging_leaves_both_parts_alone():
    a, b = {"x": (1, 1)}, {"x": (2, 2), "y": (3, 3)}
    merge(a, b)
    assert a == {"x": (1, 1)} and b == {"x": (2, 2), "y": (3, 3)}


def test_any_split_gives_the_mean_of_all_rows():
    rng = random.Random(0)
    rows = [
        (rng.choice("abcde"), rng.choice([None, *range(-50, 50)])) for _ in range(600)
    ]
    want = {}
    for key in "abcde":
        known = [v for k, v in rows if k == key and v is not None]
        want[key] = sum(known) / len(known)
    for machines in (1, 2, 7, 40):
        parts = [partial(rows[i::machines]) for i in range(machines)]
        rng.shuffle(parts)
        while len(parts) > 1:  # in pairs, in any order
            parts.append(merge(parts.pop(0), parts.pop(0)))
        assert finish(parts[0]) == want
