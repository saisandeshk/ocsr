import random

from _load import load_solution

diff = load_solution(__file__).diff


def same(got, changed=(), moved=(), removed=(), added=()):
    return got == {
        "changed": [*changed],
        "moved": [*moved],
        "removed": [*removed],
        "added": [*added],
    }


def test_the_same_data_has_no_differences():
    got = diff({"a": "1", "b": "1"}, {"b": "1", "a": "1"})
    assert same(got) and list(got) == ["changed", "moved", "removed", "added"]


def test_a_new_content_under_an_old_name():
    assert same(diff({"b": "1", "a": "1"}, {"a": "2", "b": "3"}), changed=["a", "b"])


def test_files_that_come_and_go():
    assert same(
        diff({"x": "1", "k": "1"}, {"k": "1", "z": "3", "y": "2"}),
        removed=["x"],
        added=["y", "z"],
    )


def test_a_file_with_another_name_has_moved():
    assert same(diff({"old/a": "1"}, {"new/a": "1"}), moved=[("old/a", "new/a")])


def test_a_copy_beside_the_original_is_added():
    assert same(diff({"a": "1"}, {"a": "1", "b": "1"}), added=["b"])


def test_equal_files_are_paired_in_order():
    got = diff({"c": "1", "a": "1", "b": "1"}, {"z": "1", "x": "1"})
    assert same(got, moved=[("a", "x"), ("b", "z")], removed=["c"])
    got = diff({"m": "1"}, {"z": "1", "x": "1", "y": "1"})
    assert same(got, moved=[("m", "x")], added=["y", "z"])


def test_the_moves_are_sorted_by_the_old_path():
    got = diff({"a": "1", "b": "2"}, {"z": "1", "y": "2"})
    assert same(got, moved=[("a", "z"), ("b", "y")])


def test_an_edited_file_does_not_count_as_a_place_that_was_left():
    # "a" is still there with a new content, and its old content appears at "b".
    assert same(diff({"a": "1"}, {"a": "2", "b": "1"}), changed=["a"], added=["b"])


def test_every_path_is_told_exactly_once():
    rng = random.Random(0)
    for _ in range(200):
        old, new = (
            {p: str(rng.randint(1, 4)) for p in "abcdefgh" if rng.random() < 0.6}
            for _ in range(2)
        )
        got = diff(old, new)
        told_old = got["changed"] + got["removed"] + [a for a, _ in got["moved"]]
        told_new = got["changed"] + got["added"] + [b for _, b in got["moved"]]
        assert sorted(told_old) == sorted(p for p in old if new.get(p) != old[p])
        assert sorted(told_new) == sorted(p for p in new if old.get(p) != new[p])
        assert all(old[a] == new[b] for a, b in got["moved"])
        assert not {old[p] for p in got["removed"]} & {new[p] for p in got["added"]}
