import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Database, recover = mod.Database, mod.recover


class Crash(Exception):
    """The power is gone."""


class Power:
    """Lets a number of writes to the disk happen, and then none."""

    def __init__(self, left=10**9):
        self.left, self.used = left, []

    def use(self, what):
        if self.left == 0:
            raise Crash
        self.left -= 1
        self.used.append(what)


class Disk(dict):
    def __init__(self, pages, power):
        super().__init__(pages)
        self.power = power

    def __setitem__(self, page, value):
        self.power.use(page)
        super().__setitem__(page, value)


class Log:
    def __init__(self, power):
        self.entries, self.saved, self.power = [], [], power

    def append(self, entry):
        self.entries.append(entry)

    def flush(self):
        self.power.use("log")
        self.saved = list(self.entries)


def start(left=10**9, **pages):
    power = Power(left)
    disk, log = Disk(pages, power), Log(power)
    return Database(disk, log), disk, log, power


def test_a_change_is_in_memory_and_in_the_log_only():
    db, disk, log, power = start(a=1, b=2)
    db.write("t", "a", 5)
    db.write("t", "a", 6)
    assert db.read("a") == 6 and db.read("b") == 2 and disk == {"a": 1, "b": 2}
    assert log.entries == [("change", "t", "a", 1, 5), ("change", "t", "a", 5, 6)]
    assert power.used == []


def test_a_commit_is_one_write_to_the_log():
    db, disk, log, power = start(a=1, b=2)
    db.write("t", "a", 5)
    db.write("t", "b", 6)
    db.commit("t")
    assert power.used == ["log"] and log.saved[-1] == ("commit", "t")
    assert len(log.saved) == 3 and disk == {"a": 1, "b": 2} and db.read("a") == 5


def test_the_log_goes_before_the_page():
    db, disk, log, power = start(a=1)
    db.write("t", "a", 5)
    db.evict("a")
    assert power.used == ["log", "a"] and disk["a"] == 5 and db.read("a") == 5
    assert log.saved == [("change", "t", "a", 1, 5)]


def test_a_page_whose_entries_are_saved_needs_no_flush():
    db, disk, log, power = start(a=1, b=2)
    db.write("t", "a", 5)
    db.commit("t")
    db.write("u", "b", 7)
    db.evict("a")
    assert power.used == ["log", "a"]
    db.evict("b")
    assert power.used == ["log", "a", "log", "b"]


def test_a_flush_for_one_page_serves_the_others_too():
    db, disk, log, power = start(a=1, b=2)
    db.write("t", "a", 5)
    db.write("t", "b", 6)
    db.evict("a")
    db.evict("b")
    assert power.used == ["log", "a", "b"]


def test_a_page_without_changes_is_not_written():
    db, disk, log, power = start(a=1)
    db.read("a")
    db.evict("a")
    db.write("t", "a", 5)
    db.evict("a")
    db.evict("a")
    assert power.used == ["log", "a"]


def test_what_was_not_committed_is_taken_back():
    disk = {"a": 3, "b": 2}
    saved = [("change", "t", "a", 1, 2), ("change", "t", "a", 2, 3)]
    recover(disk, saved)
    assert disk == {"a": 1, "b": 2} and len(saved) == 2


def test_what_was_committed_is_made_again():
    disk = {"a": 1, "b": 2}
    recover(
        disk, [("change", "t", "a", 1, 5), ("change", "t", "b", 2, 6), ("commit", "t")]
    )
    assert disk == {"a": 5, "b": 6}


def test_a_later_transaction_that_did_not_end():
    saved = [
        ("change", "t", "a", 1, 2),
        ("commit", "t"),
        ("change", "u", "a", 2, 3),
        ("change", "u", "a", 3, 4),
    ]
    for found in (1, 2, 3, 4):
        disk = {"a": found}
        recover(disk, saved)
        assert disk == {"a": 2}
    disk = {"a": 1}
    recover(disk, [])
    assert disk == {"a": 1}


def life(rng, db, promised):
    """Random work. promised gets the state after each commit that has returned."""
    state, owner = {p: db.read(p) for p in "abcd"}, {}
    for step in range(25):
        page, tx = rng.choice("abcd"), f"t{step % 3}.{len(promised)}"
        what = rng.random()
        if what < 0.5:
            tx = owner.setdefault(page, tx)
            db.write(tx, page, step + 10)
        elif what < 0.75:
            db.evict(page)
        elif owner:
            tx = rng.choice(sorted(set(owner.values())))
            mine = [p for p, t in owner.items() if t == tx]
            after = {**state, **{p: db.read(p) for p in mine}}
            promised.append((after, False))
            db.commit(tx)
            promised[-1] = (after, True)
            state = after
            owner = {p: t for p, t in owner.items() if t != tx}


def test_a_crash_at_any_write_keeps_exactly_what_was_promised():
    lost = 0
    for seed in range(40):
        for left in range(0, 30, 1 + seed % 3):
            db, disk, log, power = start(left, a=0, b=0, c=0, d=0)
            promised = [({"a": 0, "b": 0, "c": 0, "d": 0}, True)]
            try:
                life(random.Random(seed), db, promised)
            except Crash:
                lost += 1
            power.left = 10**9
            recover(disk, log.saved)
            # A commit that was cut off has not happened.
            want = [state for state, returned in promised if returned][-1]
            assert dict(disk) == want
    assert lost > 100


def test_the_recovery_itself_may_be_interrupted():
    saved = [
        ("change", "t", "a", 1, 2),
        ("change", "u", "b", 5, 6),
        ("commit", "t"),
        ("change", "u", "b", 6, 7),
        ("change", "v", "a", 2, 9),
    ]
    for left in range(4):
        power = Power(left)
        disk = Disk({"a": 9, "b": 6}, power)
        with pytest.raises(Crash):
            recover(disk, saved)
            power.use("the end")
            power.left = 0
            power.use("more")
        power.left = 10**9
        recover(disk, saved)
        assert dict(disk) == {"a": 2, "b": 5}
