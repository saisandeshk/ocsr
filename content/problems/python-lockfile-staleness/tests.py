import random

from _load import load_solution

mod = load_solution(__file__)
key, outdated = mod.version_key, mod.outdated


def test_each_part_counts_for_itself():
    assert key("1.9") < key("1.10") < key("1.11") < key("2.0") < key("10.0")


def test_a_longer_version_comes_after():
    assert key("1.9") < key("1.9.1") < key("1.9.1.3") < key("1.9.2")


def test_zeros_at_the_end_mean_nothing():
    assert key("1.2") == key("1.2.0") == key("1.2.0.0") and key("3") == key("3.0")
    assert key("1.0.2") != key("1.2") and key("0.0") <= key("0")


def test_a_zero_in_the_middle_counts():
    assert key("1.0.5") < key("1.1") and key("1.20") > key("1.2")


def test_marked_versions_come_before_the_real_one():
    row = [
        "1.9",
        "2.0a1",
        "2.0a2",
        "2.0b1",
        "2.0b10",
        "2.0rc1",
        "2.0",
        "2.0.1",
        "2.1a1",
        "2.1",
    ]
    mixed = row[:]
    random.Random(0).shuffle(mixed)
    assert sorted(mixed, key=key) == row


def test_a_mark_with_and_without_zeros_is_the_same():
    assert key("2rc1") == key("2.0rc1") and key("2.0rc2") > key("2rc1")


def test_a_lock_that_is_new_enough_is_fine():
    assert (
        outdated({"a": "1.9", "b": "2.0.0"}, {"a": "1.10", "b": "2", "c": "0.1"}) == []
    )


def test_missing_and_old_packages_are_named_in_order():
    got = outdated(
        {"zlib": "1.10", "attrs": "3.0", "mypy": "1.0"},
        {"zlib": "1.9.9", "mypy": "1.0"},
    )
    assert got == ["attrs", "zlib"]


def test_a_test_version_does_not_satisfy_the_real_one():
    assert (
        outdated({"a": "2.0"}, {"a": "2.0rc3"}) == ["a"]
        and outdated({"a": "2.0rc3"}, {"a": "2.0"}) == []
    )
