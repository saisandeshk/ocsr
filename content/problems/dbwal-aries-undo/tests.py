import copy
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Record, redo, undo, recover = mod.Record, mod.redo, mod.undo, mod.recover


class Crash(Exception):
    """The power is gone."""


class Power:
    def __init__(self, left=10**9):
        self.left = left

    def use(self):
        if self.left == 0:
            raise Crash
        self.left -= 1


class Disk(dict):
    def __init__(self, pages, power):
        super().__init__(pages)
        self.power = power

    def __setitem__(self, page, pair):
        self.power.use()
        lsn, rows = pair
        super().__setitem__(page, (lsn, dict(rows)))


class Paper(list):
    def __init__(self, records, power):
        super().__init__(records)
        self.power = power

    def append(self, record):
        self.power.use()
        super().append(record)


def history(rng, steps=40):
    """A random life: the log, the disk at the end, and what should be there."""
    log = [Record("CHECKPOINT_BEGIN"), Record("CHECKPOINT_END", tables=({}, {}))]
    rows = {p: {r: 100 for r in "xy"} for p in range(3)}
    memory = {p: (0, dict(r)) for p, r in rows.items()}
    disk, last = {p: (0, dict(r)) for p, r in rows.items()}, {}
    for step in range(steps):
        what, page = rng.random(), rng.randrange(3)
        if not last or (what < 0.2 and len(last) < 4):
            log.append(Record("BEGIN", f"t{step}"))
            last[f"t{step}"] = len(log)
        elif what < 0.35:
            tx = rng.choice(sorted(last))
            log.append(Record("COMMIT", tx, last[tx]))
            if rng.random() < 0.5:
                log.append(Record("END", tx, len(log)))
            del last[tx]
        elif what < 0.8:
            tx, row, add = (
                rng.choice(sorted(last)),
                rng.choice("xy"),
                rng.randint(1, 50),
            )
            log.append(Record("UPDATE", tx, last[tx], page, row, add))
            last[tx] = len(log)
            old = memory[page][1]
            memory[page] = len(log), {**old, row: old[row] + add}
        else:
            disk[page] = memory[page]
    done = {r.tx for r in log if r.kind == "COMMIT"}
    for r in log:
        if r.kind == "UPDATE" and r.tx in done:
            rows[r.page][r.row] += r.add
    return log, disk, rows


def values(disk):
    return {page: rows for page, (_, rows) in disk.items()}


def small():
    log = [
        Record("BEGIN", "t1"),
        Record("UPDATE", "t1", 1, 5, "a", 10),
        Record("BEGIN", "t2"),
        Record("UPDATE", "t2", 3, 5, "a", 100),
        Record("UPDATE", "t1", 2, 6, "b", 7),
        Record("UPDATE", "t2", 4, 6, "b", 200),
    ]
    return log, {5: (2, {"a": 10}), 6: (0, {"b": 0, "c": 1})}


def test_a_missing_change_is_made_and_a_present_one_is_not():
    log, disk = small()
    redo(disk, log, {5: 2, 6: 5})
    assert disk == {5: (4, {"a": 110}), 6: (6, {"b": 207, "c": 1})}
    redo(disk, log, {5: 2, 6: 5})
    assert disk == {5: (4, {"a": 110}), 6: (6, {"b": 207, "c": 1})}


def test_pages_that_are_not_suspected_are_not_read():
    log, disk = small()
    del disk[5]
    redo(disk, log, {6: 6})
    # Record 5 comes before the first change that can be missing.
    assert disk == {6: (6, {"b": 200, "c": 1})}
    redo(disk, log, {})
    assert disk == {6: (6, {"b": 200, "c": 1})}


def test_the_newest_change_is_taken_back_first():
    log, disk = small()
    redo(disk, log, {5: 2, 6: 5})
    undo(disk, log, {"t1": ("running", 5), "t2": ("running", 6)})
    assert values(disk) == {5: {"a": 0}, 6: {"b": 0, "c": 1}}
    assert log[6:] == [
        Record("CLR", "t2", 6, 6, "b", -200, 4),
        Record("CLR", "t1", 5, 6, "b", -7, 2),
        Record("CLR", "t2", 7, 5, "a", -100, 3),
        Record("END", "t2", 9),
        Record("CLR", "t1", 8, 5, "a", -10, 1),
        Record("END", "t1", 11),
    ]
    assert disk[5][0] == 11 and disk[6][0] == 8


def test_a_committed_transaction_stays():
    log, disk = small()
    log.append(Record("COMMIT", "t2", 6))
    redo(disk, log, {5: 2, 6: 5})
    undo(disk, log, {"t1": ("running", 5), "t2": ("committed", 7)})
    assert values(disk) == {5: {"a": 100}, 6: {"b": 200, "c": 1}}
    assert all(r.tx == "t1" for r in log[7:])


def test_what_was_taken_back_before_is_jumped_over():
    log, disk = small()
    log.append(Record("CLR", "t2", 6, 6, "b", -200, 4))
    # Page 6 was not written after the CLR: redo brings its effect.
    redo(disk, log, {5: 2, 6: 5})
    assert disk[6] == (7, {"b": 7, "c": 1})
    undo(disk, log, {"t2": ("running", 7)})
    assert log[7:] == [Record("CLR", "t2", 7, 5, "a", -100, 3), Record("END", "t2", 8)]
    assert values(disk) == {5: {"a": 10}, 6: {"b": 7, "c": 1}}


def test_random_histories_end_with_what_was_committed():
    for seed in range(150):
        log, disk, want = history(random.Random(seed))
        recover(disk, log, 1)
        assert values(disk) == want


def test_the_record_is_written_before_the_page():
    log, disk = small()
    power = Power()
    disk, log = Disk(disk, power), Paper(log, power)
    redo(disk, log, {5: 2, 6: 5})
    power.left = 1
    with pytest.raises(Crash):
        undo(disk, log, {"t2": ("running", 6)})
    assert log[-1].kind == "CLR" and disk[6] == (6, {"b": 207, "c": 1})


def test_crash_after_crash_at_every_moment():
    for seed in range(12):
        records, pages, want = history(random.Random(seed), 25)
        updates = sum(r.kind == "UPDATE" for r in records)
        won = {r.tx for r in records if r.kind == "COMMIT"}
        for step in (1, 2, 3, 5):
            power = Power()
            disk, log = Disk(pages, power), Paper(records, power)
            for _ in range(200):
                power.left = step
                try:
                    recover(disk, log, 1)
                    break
                except Crash:
                    # At least one thing gets done in each life.
                    continue
            else:
                raise AssertionError("the repair never comes to an end")
            assert values(disk) == want
            taken = sum(r.kind == "CLR" for r in log)
            open_ = sum(r.kind == "UPDATE" and r.tx not in won for r in records)
            assert taken == open_ <= updates


def test_a_pair_that_was_read_is_not_changed():
    log, disk = small()
    kept = {page: pair for page, pair in disk.items()}
    before = copy.deepcopy(kept)
    redo(disk, log, {5: 2, 6: 5})
    undo(disk, log, {"t1": ("running", 5), "t2": ("running", 6)})
    assert kept == before
