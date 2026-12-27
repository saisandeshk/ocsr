import pytest

from _load import load_solution

Registry = load_solution(__file__).Registry


def filled(n=4):
    r = Registry()
    for k in range(1, n + 1):
        assert r.add(f"{k}.pt", k / 10) == k
    return r


def test_versions_are_numbered_and_kept():
    r = filled(3)
    assert r.versions == {1: ("1.pt", 0.1), 2: ("2.pt", 0.2), 3: ("3.pt", 0.3)}


def test_a_new_version_does_not_go_live_by_itself():
    r = filled(2)
    assert r.live is None
    r.promote(1)
    r.add("new.pt", 0.99)
    assert r.live == 1


def test_an_unknown_version_cannot_go_live():
    r = filled(2)
    r.promote(2)
    for version in (3, 0, -1):
        with pytest.raises(KeyError):
            r.promote(version)
    assert r.live == 2


def test_going_back_follows_the_order_of_going_live():
    r = filled()
    for version in (2, 4, 1):
        r.promote(version)
    assert r.live == 1
    assert r.rollback() == 4 == r.live
    assert r.rollback() == 2 == r.live


def test_there_is_an_end_to_going_back():
    r = filled()
    with pytest.raises(RuntimeError):
        r.rollback()
    r.promote(3)
    with pytest.raises(RuntimeError):
        r.rollback()
    assert r.live == 3


def test_after_a_rollback_the_row_goes_on_from_there():
    r = filled()
    for version in (1, 2):
        r.promote(version)
    r.rollback()
    r.promote(3)
    assert r.rollback() == 1


def test_promoting_the_live_version_changes_nothing():
    r = filled()
    for version in (1, 2, 2, 2):
        r.promote(version)
    assert r.live == 2 and r.rollback() == 1


def test_a_version_can_be_live_twice():
    r = filled()
    for version in (1, 2, 1):
        r.promote(version)
    assert [r.rollback(), r.rollback()] == [2, 1]


def test_two_registries_know_nothing_of_each_other():
    a, b = filled(1), filled(2)
    a.promote(1)
    assert b.live is None and len(b.versions) == 2
